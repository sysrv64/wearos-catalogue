// Hopper | deterministic offline bead simulation, C++17
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <iostream>
#include <vector>
using namespace std;
constexpr int N = 60, FPS = 48, SUB = 4, T = FPS * SUB;
constexpr double dt = 1. / T, R = 11.2, wall = 230, limit = wall - R, gate = 51,
                 slope = .445;
struct V {
  double x = 0, y = 0;
  V operator+(V b) const { return {x + b.x, y + b.y}; }
  V operator-(V b) const { return {x - b.x, y - b.y}; }
  V operator*(double b) const { return {x * b, y * b}; }
  double l2() const { return x * x + y * y; }
  double len() const { return sqrt(l2()); }
};
using Set = array<V, N>;
Set p, vel;
array<int, N> releaseAt;
void bound(V &v, bool top) {
  // Coordinates are expressed in a frame with the feed chamber above the gate.
  if (!top)
    v.y = -v.y;
  double x = abs(v.x), z = v.x < 0 ? -1 : 1;
  double gap = v.y + gate + slope * x;
  if (gap > 0) {
    v.y -= gap / (1 + slope * slope);
    v.x = z * max(0., x - gap * slope / (1 + slope * slope));
  }
  double l = v.len();
  if (l > limit)
    v = v * (limit / l);
  if (!top)
    v.y = -v.y;
}
int main() {
  // The initial loose stack settles against the bowl before the cycle starts.
  for (int i = 0; i < N; i++) {
    p[i] = {(i % 12 - 5.5) * 23 + (i / 12 % 2) * 11., -201. + 20. * (i / 12)};
    releaseAt[i] = -1;
  }
  int active = -1;
  V entry;
  vector<Set> frames;
  for (int tick = -T * 2; tick < 60 * T; tick++) {
    int step = max(0, tick % T);
    if (tick >= 0 && step == T / 4) {
      double best = 1e9;
      for (int i = 0; i < N; i++)
        if (releaseAt[i] < 0 && p[i].len() < best) {
          active = i;
          best = p[i].len();
        }
      releaseAt[active] = tick;
      entry = p[active];
      if (best > 75)
        cerr << "distant " << tick / T << " " << best << "\n";
    }
    Set old = p;
    int driven = active;
    for (int i = 0; i < N; i++) {
      bool top = releaseAt[i] < 0;
      double g = tick < 0 ? -1400 : 2200;
      vel[i].y += dt * g;
      if (top && tick >= 0)
        vel[i].x -= dt * clamp(p[i].x * 12., -360., 360.);
      vel[i] = vel[i] * .995;
      p[i] = p[i] + vel[i] * dt;
    }
    if (active >= 0) {
      const double t = double(step) / T;
      auto ease = [](double x) {
        x = clamp(x, 0., 1.);
        return x * x * (3 - 2 * x);
      };
      if (t >= .69) {
        vel[active] = {
            (tick / T % 2 ? 1. : -1.) * (95. + 35. * sin(1. + tick / T)), 490};
        p[active] = {0, gate + 3};
        active = -1;
      } else {
        double x = entry.x * (1 - ease((t - .25) / .083));
        double y = entry.y * (1 - ease((t - .25) / .165)) +
                   54 * pow(max(0., (t - .56) / .13), 1.6);
        p[active] = {x,
                     min(y, -.45 * abs(x) + 1.) * (t < .56) + y * (t >= .56)};
      }
    }
    for (int j = 0; j < 9; j++) {
      for (int i = 0; i < N; i++) {
        for (int k = i + 1; k < N; k++) {
          V v = p[i] - p[k];
          double q = v.l2();
          if (q >= 4 * R * R || q < 1e-10)
            continue;
          V add = v * ((2 * R / sqrt(q) - 1) *
                       (i == active || k == active ? 1. : .5));
          if (i != active)
            p[i] = p[i] + add;
          if (k != active)
            p[k] = p[k] - add;
        }
        if (i != active)
          bound(p[i], releaseAt[i] < 0);
      }
    }
    for (int i = 0; i < N; i++)
      if (i != driven)
        vel[i] = (p[i] - old[i]) * (.998 * T);
    if (tick >= 0 && tick % SUB == 0)
      frames.push_back(p);
  }
  // Match the final resting pile to the next, reflected pile at reversal.
  // Minimise squared displacement via a minimum cost assignment.
  double u[N + 1] = {}, v[N + 1] = {};
  int match[N + 1] = {}, way[N + 1] = {};
  auto flip = [](V a) -> V { return {a.x, -a.y}; };
  for (int i = 1; i <= N; i++) {
    match[0] = i;
    int j = 0;
    array<double, N + 1> low;
    low.fill(1e12);
    bool used[N + 1] = {};
    do {
      used[j] = true;
      int a = match[j], b = 0;
      double d = 1e12;
      for (int k = 1; k <= N; k++)
        if (!used[k]) {
          double c = (p[a - 1] - flip(frames[0][k - 1])).l2() - u[a] - v[k];
          if (c < low[k])
            low[k] = c, way[k] = j;
          if (low[k] < d)
            d = low[k], b = k;
        }
      for (int k = 0; k <= N; k++)
        if (used[k])
          u[match[k]] += d, v[k] -= d;
        else
          low[k] -= d;
      j = b;
    } while (match[j]);
    do {
      int k = way[j];
      match[j] = match[k];
      j = k;
    } while (j);
  }
  // Give both ends the same footprint with a short ease at the polarity switch.
  for (int j = 1; j <= N; j++) {
    int i = match[j] - 1;
    V err = flip(frames[0][j - 1]) - p[i];
    for (int k = 0; k < 11; k++) {
      double t = double(k) / 11;
      frames[k][j - 1] = frames[k][j - 1] -
                         V{err.x, -err.y} * ((1 - t) * (1 - t) * (1 + 2 * t));
    }
  }
  // Project minute-boundary interpolation back into the chamber.
  for (int f = 0; f < 12; f++)
    for (int it = 0; it < 24; it++) {
      for (int i = 0; i < N; i++) {
        auto &a = frames[f][i];
        for (int k = 0; k < i; k++) {
          auto &b = frames[f][k];
          V d = a - b;
          double q = d.l2();
          if (q < 21.6 * 21.6 && q > 1e-9) {
            V shift = d * ((21.6 / sqrt(q) - 1) * .5);
            a = a + shift;
            b = b - shift;
          }
        }
        bound(a, true);
      }
    }
  for (auto &f : frames)
    for (auto a : f)
      for (double x : {a.x, a.y}) {
        int w = lround(x * 64);
        putchar(w & 255);
        putchar((w >> 8) & 255);
      }
}
