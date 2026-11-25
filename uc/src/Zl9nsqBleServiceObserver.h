/**
 * @file Zl9nsqBleServiceObserver.h
 */

#ifndef ADAPT_ZL9NSQ_BLE_SERVICE_OBSERVER_H
#define ADAPT_ZL9NSQ_BLE_SERVICE_OBSERVER_H

#include "Ble.h"
#include "BytesView.h"
#include "Zl9nsqBleService.h"

#include <stdint.h>

namespace adapt
{
namespace ble
{

class Zl9nsqServiceObserver
{
  using Self = Zl9nsqServiceObserver;
  using ChrKind = Zl9nsqCharacteristicKind;

public:
  template <typename Registry>
  void
  register_callbacks (Registry r)
  {
    // Subscribe to attitude data updates.
    r.template register_notify<&Self::on_notify_attitude> (ChrKind::Attitude);
  }

  void
  on_connect ()
  {
    // TODO
  }

  void
  on_connect_error ()
  {
    // TODO
  }

  void
  on_disconnect (HciStatusCode reason)
  {
    // TODO
  }

private:
  void
  on_notify_attitude (BytesView bytes)
  {
    // TODO
  }
};

} // namespace ble
} // namespace adapt

#endif
