#include <adapt/client/listener.h>

#include <adapt/client/result.h>
#include <adapt/client/support.h>

#include <fcntl.h>
#include <pthread.h>
#include <unistd.h>

#include <stdatomic.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>

#define listener_buf_size 0x400

struct incoming {
  unsigned char buf[listener_buf_size];
  size_t len;
};

struct channel {
  struct incoming icmg;
  unsigned char read_buf[listener_buf_size];
  atomic_bool icmg_out_for_delivery;
  atomic_flag busy_flag;
  pthread_mutex_t icmg_lock;
  pthread_cond_t rcvr_has_work;
};

struct sender {
  struct channel *chan;
  int serial_fd;
  atomic_flag continue_flag;
};

struct receiver {
  struct channel *chan;
  adptc_listener_callback user_cb;
  void *user_cb_env;
  atomic_flag continue_flag;
};

struct listener {
  struct channel chan;
  struct sender sndr;
  struct receiver rcvr;
  pthread_t sndr_thread;
  pthread_t rcvr_thread;
  bool is_lsning;
};

size_t const adptc_listener_incoming_buf_size = listener_buf_size;

[[nodiscard]] adptc_listener_create_result adptc_listener_try_create(void) {
  struct listener *const lsnr = malloc(sizeof(struct listener));
  if (!lsnr)
    return adptc_result_os_error(adptc_listener_create, alloc_listener, malloc);

  lsnr->chan.busy_flag = (atomic_flag)ATOMIC_FLAG_INIT;
  lsnr->sndr.continue_flag = (atomic_flag)ATOMIC_FLAG_INIT;
  lsnr->rcvr.continue_flag = (atomic_flag)ATOMIC_FLAG_INIT;
  lsnr->sndr.chan = &lsnr->chan;
  lsnr->rcvr.chan = &lsnr->chan;
  lsnr->is_lsning = false;

  int pthread_res;
  pthread_mutexattr_t lock_attr;

  pthread_res = pthread_mutexattr_init(&lock_attr);
  if (pthread_res != 0) {
    free(lsnr);
    return adptc_result_os_error(adptc_listener_create, mutexattr_init,
                                 pthread_mutexattr_init);
  }

  pthread_res = pthread_mutexattr_settype(&lock_attr, PTHREAD_MUTEX_ERRORCHECK);
  adptc_support_assert(pthread_res == 0);

  pthread_res = pthread_mutex_init(&lsnr->chan.icmg_lock, &lock_attr);
  if (pthread_res != 0) {
    adptc_support_assert(pthread_res != EINVAL);
    pthread_mutexattr_destroy(&lock_attr);
    free(lsnr);
    return adptc_result_os_error(adptc_listener_create, mutex_init,
                                 pthread_mutex_init);
  }

  pthread_res = pthread_mutexattr_destroy(&lock_attr);
  adptc_support_assert(pthread_res == 0);

  pthread_res = pthread_cond_init(&lsnr->chan.rcvr_has_work, NULL);
  if (pthread_res != 0) {
    adptc_support_assert(pthread_res != EINVAL);
    pthread_mutex_destroy(&lsnr->chan.icmg_lock);
    free(lsnr);
    return adptc_result_os_error(adptc_listener_create, cond_init,
                                 pthread_cond_init);
  }

  return adptc_result_ok_with(adptc_listener_create, lsnr);
}

static void stop_sender(struct listener *const lsnr) {
  int pthread_res;

  atomic_flag_clear(&lsnr->sndr.continue_flag);

  pthread_res = pthread_join(lsnr->sndr_thread, NULL);
  adptc_support_assert(pthread_res == 0);
}

static void stop_receiver(struct listener *const lsnr) {
  int pthread_res;

  atomic_flag_clear(&lsnr->rcvr.continue_flag);

  // If the receiver thread is waiting on the condition variable, wake it up.
  pthread_res = pthread_cond_signal(&lsnr->chan.rcvr_has_work);
  adptc_support_assert(pthread_res == 0);

  pthread_res = pthread_join(lsnr->rcvr_thread, NULL);
  adptc_support_assert(pthread_res == 0);
}

static void stop_sender_and_receiver(struct listener *const lsnr) {
  stop_sender(lsnr);
  stop_receiver(lsnr);
}

static void check_listener(struct listener *const lsnr) {
  adptc_support_assert(lsnr);
  adptc_support_assert(lsnr->sndr.chan == &lsnr->chan);
  adptc_support_assert(lsnr->rcvr.chan == &lsnr->chan);
}

void adptc_listener_destroy(adptc_listener lhnd) {
  struct listener *const lsnr = lhnd;
  check_listener(lsnr);

  int pthread_res;

  if (lsnr->is_lsning) {
    adptc_support_debug("destroy: still listening; stopping first");
    stop_sender_and_receiver(lsnr);
  }

  pthread_res = pthread_cond_destroy(&lsnr->chan.rcvr_has_work);
  adptc_support_assert(pthread_res == 0);

  pthread_res = pthread_mutex_destroy(&lsnr->chan.icmg_lock);
  adptc_support_assert(pthread_res == 0);

  free(lsnr);
}

static void check_sender(struct sender *const sndr) {
  adptc_support_assert(sndr);
}

static void *sender_routine(void *const thread_arg) {
  struct sender *const sndr = thread_arg;
  check_sender(sndr);

  enum state {
    state_read,
    state_wait,
    state_deliver,
  };

  int pthread_res;
  ssize_t read_res;

  enum state state = state_read;

  // NOTE: in-between states,
  //       check the 'continue' flag.
  //       When it is cleared, return.
  while (atomic_flag_test_and_set(&sndr->continue_flag)) {
    switch (state) {
    case state_read:
      read_res = read(sndr->serial_fd, sndr->chan->read_buf, listener_buf_size);
      if (read_res == -1) {
        if (errno == ETIMEDOUT) {
          adptc_support_debug("sender_routine: read() timed out; trying again");
          break;
        }

        adptc_support_todo;
      }

      state = state_wait;
      break;

    case state_wait:
      // Wait until the receiver thread is done using the 'incoming' structure
      // so that we can copy the read data into it.
      // NOTE: because the default state of the 'busy' flag is set,
      //       on the first iteration of this loop,
      //       we wait until the receiver thread
      //       calls adptc_listen_accept_incoming.
      //       This gives us confidence
      //       that the receiver thread
      //       will receive the condition variable signal.
      // NOTE: this is basically a spinlock.
      //       Condition variables are costly
      //       and we don't expect to be here very long.
      if (!atomic_flag_test_and_set(&sndr->chan->busy_flag))
        state = state_deliver;

      break;

    case state_deliver:
      // Copy the read data to the 'incoming' structure.
      // NOTE: this structure is protected not by a lock
      //       but by the 'busy' flag,
      //       which, when cleared,
      //       indicates that the receiver thread
      //       is not using the 'incoming' structure.
      size_t const read_len = read_res;
      memcpy(sndr->chan->icmg.buf, sndr->chan->read_buf, read_len);
      sndr->chan->icmg.len = read_len;

      // NOTE: Acquiring this lock
      //       is part of the song and dance of using condition variables.
      pthread_res = pthread_mutex_lock(&sndr->chan->icmg_lock);
      if (pthread_res != 0)
        adptc_support_todo;

      // Indicate to the receiver thread
      // that incoming serial data is available.
      atomic_store(&sndr->chan->icmg_out_for_delivery, true);

      // Release the lock
      // so that the receiver thread may wake up
      // when the condition variable is signalled.
      pthread_res = pthread_mutex_unlock(&sndr->chan->icmg_lock);
      if (pthread_res != 0)
        adptc_support_todo;

      // Wake up the receiver thread
      // (if it is waiting on the condition variable).
      pthread_res = pthread_cond_signal(&sndr->chan->rcvr_has_work);
      adptc_support_assert(pthread_res == 0);

      // While the receiver thread is processing the incoming data,
      // begin the next read.
      state = state_read;
      break;
    }
  }

  return NULL;
}

static struct incoming *try_get_incoming(struct receiver *const rcvr) {
  int pthread_res;

  // Tell the sender thread
  // that we are done using the previous incoming data.
  atomic_flag_clear(&rcvr->chan->busy_flag);

  bool should_continue;
  while ((should_continue = atomic_flag_test_and_set(&rcvr->continue_flag)) &&
         !atomic_load(&rcvr->chan->icmg_out_for_delivery)) {
    // Wait until someone tells us to wake up.
    // NOTE: waiting on a condition variable releases the lock,
    //       allowing the sender thread to acquire it
    //       and set the 'out-for-delivery' boolean.
    pthread_res =
        pthread_cond_wait(&rcvr->chan->rcvr_has_work, &rcvr->chan->icmg_lock);
    adptc_support_assert(pthread_res == 0);
  }

  // The main thread has requested us to quit.
  // Return `NULL` so that the caller knows we are done.
  if (!should_continue)
    return NULL;

  // Tell the sender thread that we received the delivery.
  atomic_store(&rcvr->chan->icmg_out_for_delivery, false);

  return &rcvr->chan->icmg;
}

static void check_receiver(struct receiver *const rcvr) {
  adptc_support_assert(rcvr);
  adptc_support_assert(rcvr->user_cb);
}

static void *receiver_routine(void *const thread_arg) {
  struct receiver *const rcvr = thread_arg;
  check_receiver(rcvr);

  int pthread_res;

  pthread_res = pthread_mutex_lock(&rcvr->chan->icmg_lock);
  if (pthread_res != 0)
    adptc_support_todo;

  struct incoming *icmg;
  while ((icmg = try_get_incoming(rcvr)))
    rcvr->user_cb(icmg, rcvr->user_cb_env);

  pthread_res = pthread_mutex_unlock(&rcvr->chan->icmg_lock);
  if (pthread_res != 0)
    adptc_support_todo;

  return NULL;
}

adptc_listener_start_result
adptc_listener_try_start(adptc_listener const lhnd, int const serial_fd,
                         adptc_listener_callback const user_cb,
                         void *const user_cb_env) {
  struct listener *const lsnr = lhnd;
  check_listener(lsnr);

  adptc_support_assert(!adptc_support_fd_is_surely_bad(serial_fd));
  adptc_support_assert(user_cb);

  int pthread_res;

  if (lsnr->is_lsning)
    return adptc_result_error(adptc_listener_start, already_listening);

  atomic_store(&lsnr->chan.icmg_out_for_delivery, false);
  atomic_flag_test_and_set(&lsnr->chan.busy_flag);
  lsnr->sndr.serial_fd = serial_fd;
  atomic_flag_test_and_set(&lsnr->sndr.continue_flag);

  pthread_res =
      pthread_create(&lsnr->sndr_thread, NULL, sender_routine, &lsnr->sndr);
  if (pthread_res != 0) {
    adptc_support_assert(pthread_res != EINVAL);
    return adptc_result_os_error(adptc_listener_start, create_sender_thread,
                                 pthread_create);
  }

  lsnr->rcvr.user_cb = user_cb;
  lsnr->rcvr.user_cb_env = user_cb_env;
  atomic_flag_test_and_set(&lsnr->rcvr.continue_flag);

  pthread_res =
      pthread_create(&lsnr->rcvr_thread, NULL, receiver_routine, &lsnr->rcvr);
  if (pthread_res != 0) {
    adptc_support_assert(pthread_res != EINVAL);
    stop_sender(lsnr);
    return adptc_result_os_error(adptc_listener_start, create_receiver_thread,
                                 pthread_create);
  }

  lsnr->is_lsning = true;

  return adptc_result_ok(adptc_listener_start);
}

void adptc_listener_stop(adptc_listener const lhnd) {
  struct listener *const lsnr = lhnd;
  check_listener(lsnr);

  if (!lsnr->is_lsning) {
    adptc_support_debug("stop: not listening; nothing to do");
    return;
  }

  stop_sender_and_receiver(lsnr);
  lsnr->is_lsning = false;
}

static void check_incoming(struct incoming *const icmg) {
  adptc_support_assert(icmg);
}

[[nodiscard]] unsigned char const *
adptc_listener_incoming_get_ptr(adptc_listener_incoming const ihnd) {
  struct incoming *const icmg = ihnd;
  check_incoming(icmg);

  return icmg->buf;
}

[[nodiscard]] size_t
adptc_listener_incoming_get_len(adptc_listener_incoming const ihnd) {
  struct incoming *const icmg = ihnd;
  check_incoming(icmg);

  return icmg->len;
}
