var decode = OpenLocationCode.decode = function(code) {
  if (!isFull(code)) {
    throw new Error('IllegalArgumentException: ' +
        'Passed Plus Code is not a valid full code: ' + code);
  }
  code = code.replace('+', '').replace(/0/g, '').toLocaleUpperCase('en-US');

  var normalLat = -LATITUDE_MAX_ * PAIR_PRECISION_;
  var normalLng = -LONGITUDE_MAX_ * PAIR_PRECISION_;
  var gridLat = 0;
  var gridLng = 0;
  var digits = Math.min(code.length, PAIR_CODE_LENGTH_);
  var pv = PAIR_FIRST_PLACE_VALUE_;
  for (var i = 0; i < digits; i += 2) {
    normalLat += CODE_ALPHABET_.indexOf(code.charAt(i)) * pv;
    normalLng += CODE_ALPHABET_.indexOf(code.charAt(i + 1)) * pv;
    if (i < digits - 2) {
      pv /= ENCODING_BASE_;
    }
  }
  var latPrecision = pv / PAIR_PRECISION_;
  var lngPrecision = pv / PAIR_PRECISION_;
  if (code.length > PAIR_CODE_LENGTH_) {
    var rowpv = GRID_LAT_FIRST_PLACE_VALUE_;
    var colpv = GRID_LNG_FIRST_PLACE_VALUE_;
    digits = Math.min(code.length, MAX_DIGIT_COUNT_);
    for (var i = PAIR_CODE_LENGTH_; i < digits; i++) {
      var digitVal = CODE_ALPHABET_.indexOf(code.charAt(i));
      var row = Math.floor(digitVal / GRID_COLUMNS_);
      var col = digitVal % GRID_COLUMNS_;
      gridLat += row * rowpv;
      gridLng += col * colpv;
      if (i < digits - 1) {
        rowpv /= GRID_ROWS_;
        colpv /= GRID_COLUMNS_;
      }
    }
    latPrecision = rowpv / FINAL_LAT_PRECISION_;
    lngPrecision = colpv / FINAL_LNG_PRECISION_;
  }
  var lat = normalLat / PAIR_PRECISION_ + gridLat / FINAL_LAT_PRECISION_;
  var lng = normalLng / PAIR_PRECISION_ + gridLng / FINAL_LNG_PRECISION_;
  return new CodeArea(
      lat,
      lng,
      lat + latPrecision,
      lng + lngPrecision,
      Math.min(code.length, MAX_DIGIT_COUNT_));
};
