def encode(latitude, longitude, codeLength=PAIR_CODE_LENGTH_):
    (latInt, lngInt) = locationToIntegers(latitude, longitude)
    return encodeIntegers(latInt, lngInt, codeLength)
