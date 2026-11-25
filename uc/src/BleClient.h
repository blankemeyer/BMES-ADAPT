/**
 * @file BleClient.h
 */

#ifndef ADAPT_BLE_CLIENT_H
#define ADAPT_BLE_CLIENT_H

#include "Ble.h"
#include "BytesView.h"

#include <bluefruit.h>

#include <stddef.h>

namespace adapt
{
namespace ble
{

/**
 * @brief Provides a simple interface for communicating over Bluetooth Low
 *        Energy (BLE) using the GATT client role.
 *
 * The @c Client class manages a connection to a single GATT service. A
 * description of the service is given by the @c Svc template parameter,
 * defining the service UUID and the UUIDs of its characteristics. In turn, the
 * @c Client class provides methods to directly read and write these
 * characteristics. In addition, @c Client::begin accepts a "service observer"
 * which can register callbacks to be invoked when 'Notify' characteristics are
 * updated.
 */
template <typename Svc, typename SvcObs> class Client
{
  using ChrKind = typename Svc::CharacteristicKind;

  static constexpr const char *DEVICE_NAME = "ADAPT Device";

  /**
   * @brief The number of characteristics.
   */
  static constexpr size_t N_CHRS = Svc::N_CHARACTERISTICS;

  // NOTE: Unfortunately, the Bluefruit API only supports C-style function
  //       pointers as callbacks, and these function pointers do not accept any
  //       custom state as parameters. Since we need to access data members of
  //       the Client class from within some of these callbacks, we therefore
  //       need a global variable that refers to the Client object. This means
  //       it is NOT POSSIBLE to create two Client objects (with the same
  //       template parameters) because there is only one g_client!!
  static Client *g_client;

public:
  explicit Client (SvcObs &svc_obs) : svc_obs{ svc_obs }
  {
    g_client = this;

    init_service ();
    init_characteristics ();
  }

  /**
   * @brief Initializes the client.
   *
   * This method must be called exactly once, before any other methods are
   * called.
   */
  bool
  begin ()
  {
    if (!Bluefruit.begin (/*prph_count=*/0, /*central_count=*/1))
      return false;

    Bluefruit.setName (DEVICE_NAME);

    setup_service ();
    setup_central (Bluefruit.Central);
    setup_characteristics ();
    register_observer_callbacks ();

    if (!setup_scanner (Bluefruit.Scanner, this->svc.uuid))
      return false;

    return true;
  }

  /**
   * @brief Reads a characteristic (blocking).
   *
   * @param[in] chr The characteristic to read.
   * @param[out] buf The buffer to read characteristic data into.
   * @param[in] buf_size The maximum amount to read into @a buf.
   * @return The number of bytes read, or 0 if there was an error.
   */
  uint16_t
  read_chr (ChrKind chr, void *buf, uint16_t buf_size)
  {
    return this->get_chr (chr).read (buf, buf_size);
  }

  /**
   * @brief Writes a characteristic (blocking).
   *
   * @param[in] chr The characteristic to write.
   * @param[in] bytes The characteristic data.
   * @return The number of bytes written.
   */
  size_t
  write_chr (ChrKind chr, BytesView bytes)
  {
    uint16_t res
        = this->get_chr (chr).write (bytes.get_ptr (), bytes.get_count ());

    return static_cast<size_t> (res);
  }

private:
  using NotifyCallback = void (SvcObs::*) (BytesView);

  /**
   * @brief A visitor that helps implement the @c SvcObs::register_callbacks
   *        functionality.
   */
  class ObsCallbackRegistry
  {
  public:
    explicit ObsCallbackRegistry (Client &client) : client{ client } {}

    // Delegate everything to the Client class.

    template <NotifyCallback Callback>
    void
    register_notify (ChrKind chr_kind)
    {
      this->client.register_notify_callback<Callback> (chr_kind);
    }

  private:
    Client &client;
  };

  friend ObsCallbackRegistry;

  BLEClientCharacteristic &
  get_chr (ChrKind kind)
  {
    return this->chrs[Svc::chr_kind_to_index (kind)];
  }

  const BLEClientCharacteristic &
  get_chr (ChrKind kind) const
  {
    return this->chrs[Svc::chr_kind_to_index (kind)];
  }

  /**
   * @brief Registers a callback for when a 'Notify' characteristic is
   *        updated.
   */
  template <NotifyCallback Callback>
  void
  register_notify_callback (ChrKind chr)
  {
    // 'Callback' is a template parameter because we need to create a function
    // that invokes the callback, but the callback cannot be passed in as a
    // parameter. (This is a limitation of the Bluefruit API.) Therefore we use
    // templates to construct at compile time a function that invokes the
    // callback.
    auto callback
        = [] (BLEClientCharacteristic *chr_, uint8_t *data, uint16_t len)
      {
        BytesView bytes{ data, static_cast<size_t> (len) };

        (g_client->svc_obs.*Callback) (bytes);
      };

    this->get_chr (chr).setNotifyCallback (callback);
    this->chr_has_notify[Svc::chr_kind_to_index (chr)] = true;
  }

  /**
   * @brief Registers callbacks defined by the service observer using the
   *        visitor pattern.
   */
  void
  register_observer_callbacks ()
  {
    ObsCallbackRegistry r{ *this };

    this->svc_obs.register_callbacks (r);
  }

  void
  init_service ()
  {
    // Set service UUID.
    this->svc.uuid.set (Svc::UUID.as_bytes ());
  }

  void
  init_characteristics ()
  {
    size_t i;

    // Set characteristic UUIDs.
    for (i = 0; i < N_CHRS; i++)
      this->chrs[i].uuid.set (Svc::CHARACTERISTICS[i].uuid.as_bytes ());
  }

  void
  setup_service ()
  {
    this->svc.begin ();
  }

  static void
  setup_central (BLECentral &cen)
  {
    cen.setConnectCallback (on_connect);
    cen.setDisconnectCallback (on_disconnect);
  }

  void
  setup_characteristics ()
  {
    size_t i;

    for (i = 0; i < N_CHRS; i++)
      this->chrs[i].begin ();
  }

  static void
  on_advert_found (ble_gap_evt_adv_report_t *report)
  {
    Bluefruit.Central.connect (report);
  }

  static bool
  setup_scanner (BLEScanner &scn, BLEUuid uuid)
  {
    scn.setRxCallback (on_advert_found);
    scn.restartOnDisconnect (true);
    scn.setInterval (160, 80);
    scn.filterUuid (uuid);
    scn.useActiveScan (false);

    return scn.start ();
  }

  bool
  discover_service (uint16_t conn_handle)
  {
    return this->svc.discover (conn_handle);
  }

  bool
  discover_characteristics ()
  {
    size_t i;

    // TODO: On failure, indicate to caller which characteristic was not found
    for (i = 0; i < N_CHRS; i++)
      if (!this->chrs[i].discover ())
        return false;

    return true;
  }

  bool
  enable_notify_characteristics ()
  {
    size_t i;

    // TODO: On failure, indicate to caller for which characteristic
    //       notifications could not be enabled
    for (i = 0; i < N_CHRS; i++)
      if (this->chr_has_notify[i] && !this->chrs[i].enableNotify ())
        return false;

    return true;
  }

  static void
  on_connect (uint16_t handle)
  {
    Client &cl = *g_client;

    if (!cl.discover_service (handle) || !cl.discover_characteristics ()
        || !cl.enable_notify_characteristics ())
      {
        Bluefruit.disconnect (handle);
        cl.svc_obs.on_connect_error ();
      }
    else
      cl.svc_obs.on_connect ();
  }

  static void
  on_disconnect (uint16_t handle, HciStatusCode reason)
  {
    Client &cl = *g_client;

    cl.svc_obs.on_disconnect (reason);
  }

  BLEClientService svc;
  BLEClientCharacteristic chrs[N_CHRS]{};
  SvcObs &svc_obs;
  bool chr_has_notify[N_CHRS]{};
};

template <typename Svc, typename SvcObs>
Client<Svc, SvcObs> *Client<Svc, SvcObs>::g_client = nullptr;

} // namespace ble
} // namespace adapt

#endif
