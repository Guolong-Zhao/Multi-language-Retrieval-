def locationToIntegers(latitude, longitude):
    latVal = int(math.floor(latitude * FINAL_LAT_PRECISION_))
    latVal += LATITUDE_MAX_ * FINAL_LAT_PRECISION_
    if latVal < 0:
        latVal = 0
    elif latVal >= 2 * LATITUDE_MAX_ * FINAL_LAT_PRECISION_:
        latVal = 2 * LATITUDE_MAX_ * FINAL_LAT_PRECISION_ - 1

    lngVal = int(math.floor(longitude * FINAL_LNG_PRECISION_))
    lngVal += LONGITUDE_MAX_ * FINAL_LNG_PRECISION_
    if lngVal < 0:
        lngVal = lngVal % (2 * LONGITUDE_MAX_ * FINAL_LNG_PRECISION_)
    elif lngVal >= 2 * LONGITUDE_MAX_ * FINAL_LNG_PRECISION_:
        lngVal = lngVal % (2 * LONGITUDE_MAX_ * FINAL_LNG_PRECISION_)
    return (latVal, lngVal)
