/**
 * @file Ble.h
 */

#ifndef ADAPT_BLE_H
#define ADAPT_BLE_H

#include <stdint.h>

namespace adapt
{
namespace ble
{

/**
 * @brief A Host Controller Interface (HCI) status code.
 *
 * For a list of possible status codes, see the <tt>ble_hci.h</tt> header file
 * in the nRF52 SoftDevice library.
 */
using HciStatusCode = uint8_t;

/**
 * @brief A 128-bit UUID for e.g. Bluetooth Low Energy GATT service and
 *        characteristic UUIDs.
 */
class Uuid
{
  /**
   * @brief The number of bytes.
   */
  static constexpr unsigned LENGTH{ 16 };

  using u8 = uint8_t;
  using Bytes = u8[LENGTH];

public:
  /**
   * @brief Constructs a full 128-bit UUID from individual bytes.
   */
  constexpr explicit Uuid (u8 a, u8 b, u8 c, u8 d, u8 e, u8 f, u8 g, u8 h,
                           u8 i, u8 j, u8 k, u8 l, u8 m, u8 n, u8 o, u8 p)
      : bytes{ a, b, c, d, e, f, g, h, i, j, k, l, m, n, o, p }
  {
  }

  Uuid () = delete;

  [[nodiscard]] constexpr const Bytes &
  as_bytes () const
  {
    return this->bytes;
  }

private:
  Bytes bytes;
};

/**
 * @brief Describes a GATT characteristic.
 */
struct Characteristic
{
  Uuid uuid;
};

} // namespace ble
} // namespace adapt

#endif
