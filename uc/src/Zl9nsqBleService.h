/**
 * @file Zl9nsqBleService.h
 */

#ifndef ADAPT_ZL9NSQ_BLE_SERVICE_H
#define ADAPT_ZL9NSQ_BLE_SERVICE_H

#include "Ble.h"

#include <stddef.h>
#include <stdint.h>

namespace adapt
{
namespace ble
{

/**
 * @brief A kind of characteristic of the ZL9NSQ IMU GATT service.
 */
enum class Zl9nsqCharacteristicKind : uint8_t
{
  Config,
  Attitude, ///< The characteristic that reports 3D orientation information.
  Status,   ///< The characteristic that reports system status information.
};

/**
 * @brief Definitions for the ZL9NSQ IMU GATT service.
 *
 * This is an implementation of the @e Service interface for the
 * @ref ble::Client class.
 */
class Zl9nsqService
{
public:
  using CharacteristicKind = Zl9nsqCharacteristicKind;

  // NOTE: These UUIDs are found in the ZL9NSQ datasheet.

  /**
   * @brief The service UUID.
   */
  static constexpr Uuid UUID{ 0xAE, 0xC9, 0x00, 0x00, 0x6E, 0x7A, 0x4B, 0xC2,
                              0x9A, 0x4C, 0x4C, 0xDA, 0x7A, 0x72, 0x8F, 0x58 };

  static constexpr size_t N_CHARACTERISTICS = 3;

  static constexpr Characteristic CHARACTERISTICS[N_CHARACTERISTICS] = {
    /* Config */ { Uuid{ 0xAE, 0xC9, 0x10, 0x01, 0x6E, 0x7A, 0x4B, 0xC2, 0x9A,
                         0x4C, 0x4C, 0xDA, 0x7A, 0x72, 0x8F, 0x58 } },
    /* Attitude */
    { Uuid{ 0xAE, 0xC9, 0x10, 0x02, 0x6E, 0x7A, 0x4B, 0xC2, 0x9A, 0x4C, 0x4C,
            0xDA, 0x7A, 0x72, 0x8F, 0x58 } },
    /* Status */
    { Uuid{ 0xAE, 0xC9, 0x10, 0x03, 0x6E, 0x7A, 0x4B, 0xC2, 0x9A, 0x4C, 0x4C,
            0xDA, 0x7A, 0x72, 0x8F, 0x58 } },
  };

  static constexpr size_t
  chr_kind_to_index (CharacteristicKind kind)
  {
    return static_cast<size_t> (kind);
  }
};

} // namespace ble
} // namespace adapt

#endif
