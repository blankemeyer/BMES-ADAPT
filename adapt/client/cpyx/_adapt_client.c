#include <Python.h>

#include <adapt/client/listener.h>
#include <adapt/client/report.h>
#include <adapt/client/request.h>
#include <adapt/client/serial.h>

#include <assert.h>
#include <limits.h>
#include <stddef.h>

#define MODULESTATE_TYPE_LISTENER 0
#define MODULESTATE_TYPE_INCOMING_REPORTS 1
#define MODULESTATE_TYPE_REPORT 2

typedef struct {
  // clang-format off
  PyObject_HEAD
  adptc_listener lsnr;
  adptc_report_decoder reprt_decdr;
  PyObject *callable;
  PyObject *callable_env;
  // clang-format on
} ListenerObject;

typedef struct {
  // clang-format off
  PyObject_HEAD
  ListenerObject *lsnr;
  adptc_listener_incoming icmg;
  size_t i;
  // clang-format on
} IncomingReportsObject;

typedef struct {
  // clang-format off
  PyObject_HEAD
  struct adptc_report it;
  // clang-format on
} ReportObject;

typedef struct {
  PyTypeObject *type[3];
} modulestate;

static PyObject *module_configure_serial([[maybe_unused]] PyObject *const self,
                                         PyObject *const serial_file) {
  int const serial_fd = PyObject_AsFileDescriptor(serial_file);
  if (serial_fd < 0) {
    PyErr_SetString(PyExc_ValueError, "argument must be file");
    return NULL;
  }

  // TODO: check error
  adptc_serial_try_configure(serial_fd);

  Py_RETURN_NONE;
}

static PyObject *module_send_request([[maybe_unused]] PyObject *const self,
                                     PyObject *const args) {
  PyObject *serial_file = NULL;
  PyObject *request_obj = NULL;
  if (!PyArg_ParseTuple(args, "OO", &serial_file, &request_obj))
    return NULL;

  int const serial_fd = PyObject_AsFileDescriptor(serial_file);
  if (serial_fd < 0) {
    PyErr_SetString(PyExc_ValueError, "argument 1 must be file");
    return NULL;
  }

  if (!PyLong_Check(request_obj)) {
    PyErr_SetString(PyExc_ValueError, "argument 2 must be int");
    return NULL;
  }

  long const request = PyLong_AsLong(request_obj);
  if (request == -1 && PyErr_Occurred())
    return NULL;

  if (request < 0) {
    PyErr_SetString(PyExc_ValueError, "argument 2 must be non-negative");
    return NULL;
  }

  if (request > UCHAR_MAX) {
    PyErr_SetString(PyExc_OverflowError, "argument 2 must not exceed 255");
    return NULL;
  }

  // TODO: check error
  adptc_request_try_send(serial_fd, request);

  Py_RETURN_NONE;
}

static PyMethodDef module_methods[] = {
    {.ml_name = "configure_serial",
     .ml_meth = module_configure_serial,
     .ml_flags = METH_O,
     .ml_doc = PyDoc_STR("Configures a valid and open file descriptor as an "
                         "ADAPT serial interface.")},
    {
        .ml_name = "send_request",
        .ml_meth = module_send_request,
        .ml_flags = METH_VARARGS,
        .ml_doc = PyDoc_STR("Sends a request to the ADAPT serial interface."),
    },
    {0}};

PyDoc_STRVAR(module_doc,
             "Low-level Python bindings to the ADAPT client library.");

static struct PyModuleDef module_def = {
    PyModuleDef_HEAD_INIT,       .m_name = "_adapt_client",
    .m_doc = module_doc,         .m_size = sizeof(modulestate),
    .m_methods = module_methods,
};

static void IncomingReports_dealloc(IncomingReportsObject *const self) {
  Py_DECREF(self->lsnr);
  PyObject_Del(self);
}

static PyObject *IncomingReports_next(IncomingReportsObject *const self) {
  ListenerObject *const lsnr = self->lsnr;

  unsigned char const *const icmg_ptr =
      adptc_listener_incoming_get_ptr(self->icmg);
  size_t const icmg_len = adptc_listener_incoming_get_len(self->icmg);

  struct adptc_report const *reprt;
  while (self->i < icmg_len && !(reprt = adptc_report_decoder_feed(
                                     lsnr->reprt_decdr, icmg_ptr[self->i])))
    self->i++;

  // TODO

  return NULL;
}

static PyObject *Listener_new(PyTypeObject *const type,
                              [[maybe_unused]] PyObject *const args,
                              [[maybe_unused]] PyObject *const kwds) {
  ListenerObject *const self = PyObject_New(ListenerObject, type);
  if (!self)
    return NULL;

  // TODO: don't unwrap
  self->lsnr = adptc_listener_try_create().ok;
  if (!self->lsnr) {
    Py_DECREF(self);
    return NULL;
  }

  self->callable = NULL;

  return (PyObject *)self;
}

static void Listener_dealloc(ListenerObject *const self) {
  adptc_listener_destroy(self->lsnr);
  Py_XDECREF(self->callable);
  PyObject_Del(self);
}

static void Listener_on_incoming(ListenerObject *const self,
                                 adptc_listener_incoming const icmg) {
  PyObject *const mod = PyState_FindModule(&module_def);
  assert(mod);

  modulestate *const mod_state = PyModule_GetState(mod);
  assert(mod_state);

  IncomingReportsObject *const icmg_reprts =
      PyObject_New(IncomingReportsObject,
                   mod_state->type[MODULESTATE_TYPE_INCOMING_REPORTS]);
  icmg_reprts->icmg = icmg;
  icmg_reprts->i = 0;
  Py_INCREF(self);
  icmg_reprts->lsnr = self;

  PyObject *const callable_args =
      PyTuple_Pack(2, icmg_reprts, self->callable_env);
  if (!callable_args)
    return;

  PyObject_Call(self->callable, callable_args, NULL);
}

static void listener_callback(adptc_listener_incoming const icmg,
                              void *const callback_env) {
  ListenerObject *const self = callback_env;
  assert(self);

  PyGILState_STATE const gstate = PyGILState_Ensure();
  Listener_on_incoming(self, icmg);
  PyGILState_Release(gstate);
}

static int Listener_init(ListenerObject *const self, PyObject *const args,
                         [[maybe_unused]] PyObject *const kwds) {
  PyObject *serial_file;
  PyObject *callable;
  PyObject *callable_env;
  if (!PyArg_ParseTuple(args, "OOO", &serial_file, &callable, &callable_env))
    return -1;

  int const serial_fd = PyObject_AsFileDescriptor(serial_file);
  if (serial_fd < 0) {
    PyErr_SetString(PyExc_ValueError, "argument 1 must be file");
    return -1;
  }

  if (!PyCallable_Check(callable)) {
    PyErr_SetString(PyExc_ValueError, "argument 2 must be callable");
    return -1;
  }

  adptc_listener_stop(self->lsnr);

  // Replace our strong reference to the previous callable (if any)
  // with a strong reference to the new callable.
  // TODO: is this sound?
  Py_INCREF(callable);
  Py_INCREF(callable_env);
  Py_XDECREF(self->callable);
  Py_XDECREF(self->callable_env);
  self->callable = callable;
  self->callable_env = callable_env;

  // TODO: check error
  adptc_serial_try_configure(serial_fd);
  adptc_listener_try_start(self->lsnr, serial_fd, listener_callback, self);

  return 0;
}

static PyMethodDef incoming_reports_methods[] = {{0}};

static PyType_Slot incoming_reports_type_slots[] = {
    {Py_tp_dealloc, IncomingReports_dealloc},
    {Py_tp_doc, PyDoc_STR("Incoming ADAPT reports.")},
    {Py_tp_iternext, IncomingReports_next},
    {Py_tp_methods, incoming_reports_methods},
    {0, 0}};

static PyType_Spec incoming_reports_type_spec = {
    .name = "_adapt_client.IncomingReports",
    .basicsize = sizeof(IncomingReportsObject),
    .itemsize = 0,
    .flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE |
             Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .slots = incoming_reports_type_slots,
};

static PyMethodDef listener_methods[] = {{0}};

static PyType_Slot listener_type_slots[] = {
    {Py_tp_dealloc, Listener_dealloc},
    {Py_tp_doc, PyDoc_STR("Listens for incoming ADAPT reports.")},
    {Py_tp_methods, listener_methods},
    {Py_tp_init, Listener_init},
    {Py_tp_new, Listener_new},
    {0}};

static PyType_Spec listener_type_spec = {
    .name = "_adapt_client.Listener",
    .basicsize = sizeof(ListenerObject),
    .itemsize = 0,
    .flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE,
    .slots = listener_type_slots,
};

static PyMethodDef report_methods[] = {{0}};

static PyType_Slot report_type_slots[] = {
    {Py_tp_doc, PyDoc_STR("An ADAPT report.")},
    {Py_tp_methods, report_methods},
    {0, 0},
};

static PyType_Spec report_type_spec = {
    .name = "_adapt_client.Report",
    .basicsize = sizeof(ReportObject),
    .itemsize = 0,
    .flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE |
             Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .slots = report_type_slots,
};

struct module_type_def {
  char const *name;
  PyType_Spec *spec;
  int state_type;
};

static struct module_type_def const module_type_defs[] = {
    {.name = "IncomingReports",
     .spec = &incoming_reports_type_spec,
     .state_type = MODULESTATE_TYPE_INCOMING_REPORTS},
    {.name = "Listener",
     .spec = &listener_type_spec,
     .state_type = MODULESTATE_TYPE_LISTENER},
    {.name = "Report",
     .spec = &report_type_spec,
     .state_type = MODULESTATE_TYPE_REPORT},
    {0}};

static int add_type_from_def(PyObject *const mod, modulestate *const state,
                             struct module_type_def const *const ty_def) {
  PyObject *const type = PyType_FromSpec(ty_def->spec);
  if (!type)
    return -1;

  if (Py_TYPE(type) != &PyType_Type)
    return -1;

  Py_INCREF(type);
  if (PyModule_AddObject(mod, ty_def->name, type) < 0) {
    Py_DECREF(type);
    return -1;
  }

  state->type[ty_def->state_type] = (PyTypeObject *)type;

  return 0;
}

PyMODINIT_FUNC PyInit__adapt_client(void) {
  PyObject *const mod = PyModule_Create(&module_def);
  if (!mod)
    return NULL;

  modulestate *const state = PyModule_GetState(mod);
  assert(state);

  for (struct module_type_def const *ty_def = module_type_defs; ty_def->name;
       ty_def++) {
    if (add_type_from_def(mod, state, ty_def) < 0) {
      Py_DECREF(mod);
      return NULL;
    }
  }

  return mod;
}
