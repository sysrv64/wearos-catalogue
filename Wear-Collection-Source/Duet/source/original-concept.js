// Local time is Almaty. Supply a contemporary offset difference for London.
const {
  black,
  word,
  move,
  run,
  path,
  dot,
  turn,
  line,
  fmt,
} = require("./draw");
module.exports = function Duet(h = 10, m = 24, s = 0, delta = -5) {
  const top = (h + delta + 24) % 24;
  const ice = "#AED8FF",
    sun = "#FFD659",
    milk = "#FFF4E2";
  let face =
    black +
    path("M240 0V240H0 A240 240 0 0 1 240 0Z", "#0E172C") +
    path("M0 240H240V480 A240 240 0 0 1 0 240Z", "#291B0B");
  function mark(x, y, hour, c, bg) {
    if (hour < 6 || hour >= 18)
      return dot(x, y, 16, c) + dot(x + 8, y - 7, 14, bg);
    return (
      dot(x, y, 9, c) +
      run(8, (i) => turn(i * 45, x, y, line([x, y - 14], [x, y - 18], c, 3.2)))
    );
  }
  face +=
    mark(110, 86, top, ice, "#0E172C") +
    word("LON", "tiny", 22, 166, 86, milk, 61);
  face += word(fmt(top), "soft", 91, 134, 168, ice, 173);
  face +=
    mark(96, 279, h, sun, "#291B0B") +
    word("ALA", "tiny", 22, 156, 279, milk, 62);
  face += word(fmt(h), "soft", 89, 152, 353, sun, 143);
  face += dot(253, 221, 10.5, ice) + dot(253, 259, 10.5, sun);
  face += word(fmt(m), "slim", 153, 350, 240, milk, 151, 0.085);
  return face;
};
