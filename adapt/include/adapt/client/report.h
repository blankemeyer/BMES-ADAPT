/// \file
/// \brief
/// ADAPT reports.

#ifndef ADAPT_CLIENT_REPORT_H
#define ADAPT_CLIENT_REPORT_H

#include <adapt/client/result.h>

/// \brief
/// A decoded report body.
union adptc_report_body {
  float force_measurement;
};

/// \brief
/// A decoded report.
struct adptc_report {
  unsigned char code;
  union adptc_report_body body;
};

/// \class adptc_report_decoder
/// \brief
/// Decodes ADAPT reports.
typedef void *adptc_report_decoder;

/// \cond
ADPTC_RESULT_WITH_OK_TYPE_AND_OS_ERROR(
    adptc_report_decoder_create_result, adptc_report_decoder,
    adptc_report_decoder_create_result_k_alloc_decoder_error)
/// \endcond

/// \brief
/// Retrieves a human-readable description of a report code.
///
/// \param[in] code
/// The report code.
/// \return
/// A string describing the report code.
[[nodiscard]] char const *adptc_report_code_to_str(unsigned char code);

/// \brief
/// Umarshalls an ADAPT single-precision floating-point number.
///
/// \a marsh is assumed to be in the IEEE 754 \e binary32 format.
///
/// \param[in] marsh
/// The marshalled float.
/// \return
/// The unmarshalled float.
[[nodiscard]] float adptc_report_unmarshall_float(unsigned long marsh);

/// \public \static \memberof adptc_report_decoder
/// \brief
/// Attempts to create a new report decoder.
adptc_report_decoder_create_result adptc_report_decoder_try_create(void);

/// \public \memberof adptc_report_decoder
/// \brief
/// Destroys the report decoder.
///
/// Resources owned by \a decoder are released.
///
/// On return from this method,
/// \a decoder no longer exists
/// and must not be used in further method calls.
void adptc_report_decoder_destroy(adptc_report_decoder decoder);

/// \public \memberof adptc_report_decoder
/// \brief
/// Feeds the decoder one incoming byte.
///
/// If \a byte is determined to terminate a report,
/// a pointer to the decoded report is returned.
///
/// \param[in] byte
/// The incoming byte.
/// \return
/// A pointer to the decoded report,
/// or \c NULL if \a byte does not terminate a report.
struct adptc_report const *
adptc_report_decoder_feed(adptc_report_decoder decoder, unsigned char byte);

#endif // ADAPT_CLIENT_REPORT_H
