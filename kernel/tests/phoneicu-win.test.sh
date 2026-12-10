# Patch 0091: a profile runs on the ICU data a release has beside the kernel for
# Android (icudtl-android.dat, Chrome on Android's own), named by --proteus-icu-data.
# Read on a Galaxy S26 Ultra and a Z Fold7: 73 currencies and 11 collations ("dict"
# among them); Chrome on a computer lists 159 and 10.
# Sourced by win-test.sh, which provides run/field/check/differ and $WORK.

if [ ! -f "$(dirname "$KERNEL")/icudtl-android.dat" ]; then
  echo "SKIP a phone's ICU data: no icudtl-android.dat beside the kernel"
  return 0 2>/dev/null || true
fi
COMPUTER_INTL=$(run intl.html)
PHONE_INTL=$(run intl.html --proteus-icu-data=icudtl-android.dat)
check "control: a computer's 159 currencies"           "$(field "$COMPUTER_INTL" currency)" "159"
check "a phone's ICU data: 73 currencies, as both Galaxies list" "$(field "$PHONE_INTL" currency)" "73"
check "and 11 collations, with dict"                    "$(field "$PHONE_INTL" collation)/$(field "$PHONE_INTL" dict)" "11/true"
check "the other lists as a computer's"                 "$(field "$PHONE_INTL" timeZone)/$(field "$PHONE_INTL" unit)" "418/45"
check "a name that is no bare .dat file is not taken"   "$(field "$(run intl.html --proteus-icu-data=../icudtl-android.dat)" currency)" "159"
