/**
 * @file BytesView.h
 */

#ifndef ADAPT_BYTES_VIEW_H
#define ADAPT_BYTES_VIEW_H

#include <stddef.h>

namespace adapt
{

/**
 * @brief An immutable view over some bytes in memory.
 */
class BytesView
{
public:
  constexpr explicit BytesView (const unsigned char *ptr, size_t count)
      : ptr{ ptr }, count{ count }
  {
  }

  // There is no default constructor. The view must be made over actual data.
  BytesView () = delete;

  [[nodiscard]] constexpr const unsigned char *
  get_ptr () const
  {
    return this->ptr;
  }

  [[nodiscard]] constexpr size_t
  get_count () const
  {
    return this->count;
  }

  constexpr const unsigned char &
  operator[] (size_t idx) const
  {
    return this->ptr[idx];
  }

private:
  const unsigned char *ptr;
  size_t count;
};

} // namespace adapt

#endif
