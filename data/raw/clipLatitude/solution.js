var clipLatitude = function(latitude) {
  return Math.min(90, Math.max(-90, latitude));
};
