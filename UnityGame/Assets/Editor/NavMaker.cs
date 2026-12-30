using System;
using System.Collections.Generic;
using System.Linq;
using UA;
using UnityEngine;

/// <summary>
/// The ways of the bots over a finished map, on every level of it: the ground, floors, stairs, roofs, tunnels. The
/// map is felt out with rays and a man-sized capsule on a fine grid (0.75 m); from that a few points are chosen (close
/// together in rooms and doorways, far apart in the open) and joined where one really can walk from one to the other.
/// </summary>
public static class NavMaker
{
    private const float Cell = 0.75f, Body = 0.3f;
    private const int Mask = World.EnvMask | (1 << World.FenceLayer);

    private class Spot
    {
        public Vector3 P;
        public readonly List<int> Next = new List<int>(8);
        public float Clear = 1e9f, Far = 1e9f;
        public int Seed = -1, From = -1, Node = -1;
    }

    /// <summary>Fills the layout's waypoints, links and spawns. 'half': how far from the centre one can go; 'spawn': where players may come in.</summary>
    public static void Build(MapLayout layout, float half, Func<Vector3, bool> spawn = null, int spawns = 70)
    {
        var watch = System.Diagnostics.Stopwatch.StartNew();
        Physics.SyncTransforms();
        var spots = new List<Spot>();
        int n = Mathf.FloorToInt(half / Cell);
        int side = 2 * n + 1;
        var columns = new List<int>[side, side];
        var c = layout.Center;
        for (int gx = 0; gx < side; gx++)
            for (int gz = 0; gz < side; gz++)
            {
                var list = columns[gx, gz] = new List<int>(2);
                float x = c.x + (gx - n) * Cell, z = c.z + (gz - n) * Cell, y = c.y + 60f;
                for (int k = 0; k < 12; k++)
                {
                    // (one collider gives only its first hit: the ray goes on from just under it)
                    if (!Physics.Raycast(new Vector3(x, y, z), Vector3.down, out var hit, y - c.y + 14f, World.EnvMask, QueryTriggerInteraction.Ignore)) break;
                    y = hit.point.y - 0.05f;
                    if (hit.normal.y < 0.02f) continue;
                    var place = hit.point;
                    if ((hit.normal.y < 0.66f || !Stands(place)) && !Beside(ref place)) continue;
                    list.Add(spots.Count);
                    spots.Add(new Spot { P = place });
                }
            }
        // who can step to whom
        var steps = new[] { (1, 0), (0, 1), (1, 1), (1, -1) };
        for (int gx = 0; gx < side; gx++)
            for (int gz = 0; gz < side; gz++)
                foreach (int i in columns[gx, gz])
                    foreach (var (dx, dz) in steps)
                    {
                        int qx = gx + dx, qz = gz + dz;
                        if (qx >= side || qz < 0 || qz >= side) continue;
                        // (every level near enough, not the nearest alone: under a stair's first step there is ground too)
                        foreach (int j in columns[qx, qz])
                        {
                            if (Mathf.Abs(spots[j].P.y - spots[i].P.y) >= 1.0f || !Walk(spots[i].P, spots[j].P)) continue;
                            spots[i].Next.Add(j);
                            spots[j].Next.Add(i);
                        }
                    }
        // the largest whole: what stands apart (a wall's top, a closed space) is left out
        var group = new int[spots.Count];
        for (int i = 0; i < group.Length; i++) group[i] = -1;
        var sizes = new List<int>();
        var queue = new Queue<int>();
        for (int i = 0; i < spots.Count; i++)
        {
            if (group[i] >= 0) continue;
            int size = 0;
            queue.Enqueue(i);
            group[i] = sizes.Count;
            while (queue.Count > 0)
            {
                int k = queue.Dequeue();
                size++;
                foreach (int j in spots[k].Next)
                    if (group[j] < 0) { group[j] = sizes.Count; queue.Enqueue(j); }
            }
            sizes.Add(size);
        }
        if (sizes.Count == 0) { Debug.LogError($"[Map] ways of Error: {layout.Name} has no ground to walk on"); return; }
        int main = sizes.IndexOf(sizes.Max());
        // how far each place is from what is in the way
        foreach (int i in Enumerable.Range(0, spots.Count))
            if (group[i] == main && spots[i].Next.Count < 8) { spots[i].Clear = 0f; queue.Enqueue(i); }
        while (queue.Count > 0)
        {
            var s = spots[queue.Dequeue()];
            foreach (int j in s.Next)
                if (spots[j].Clear > s.Clear + Cell) { spots[j].Clear = s.Clear + Cell; queue.Enqueue(j); }
        }
        // the points: the clearest places first, each keeping the others off as far as it is clear
        var rng = new System.Random(11);
        var order = Enumerable.Range(0, spots.Count).Where(i => group[i] == main).OrderByDescending(i => Mathf.Min(6f, Mathf.Round(spots[i].Clear / 1.5f)) + (float)rng.NextDouble() * 0.4f).ToList();
        var points = new List<Vector3>();
        var at = new List<int>();
        foreach (int i in order)
        {
            if (spots[i].Seed >= 0) continue;
            float reach = Mathf.Clamp(1.5f + 0.95f * spots[i].Clear, 2f, 6.5f);
            spots[i].Seed = spots[i].Node = points.Count;
            points.Add(spots[i].P);
            at.Add(i);
            Spread(spots, new[] { i }, reach, true);
        }
        // whose place each spot is, and the ways between neighbours
        foreach (var s in spots) { s.Seed = -1; s.Far = 1e9f; s.From = -1; }
        for (int k = 0; k < at.Count; k++) spots[at[k]].Seed = k;
        Spread(spots, at, 1e8f, false);
        var border = new Dictionary<(int, int), (float d, int a, int b)>();
        foreach (int i in order)
            foreach (int j in spots[i].Next)
            {
                int a = spots[i].Seed, b = spots[j].Seed;
                if (a >= b || a < 0) continue;
                float d = spots[i].Far + spots[j].Far + Vector3.Distance(spots[i].P, spots[j].P);
                if (!border.TryGetValue((a, b), out var old) || d < old.d) border[(a, b)] = (d, i, j);
            }
        var links = new HashSet<(int, int)>();
        void Link(int a, int b) { if (a != b) links.Add(a < b ? (a, b) : (b, a)); }
        int Node(int i)
        {
            if (spots[i].Node < 0) { spots[i].Node = points.Count; points.Add(spots[i].P); }
            return spots[i].Node;
        }
        void Connect(List<int> path, int from, int to)
        {
            if (to - from <= 1 || Straight(spots[path[from]].P, spots[path[to]].P)) { Link(Node(path[from]), Node(path[to])); return; }
            // round the corner: the place in the middle third with the most room
            int third = (to - from) / 3, best = (from + to) / 2;
            for (int k = from + Mathf.Max(1, third); k <= to - Mathf.Max(1, third); k++)
                if (spots[path[k]].Clear > spots[path[best]].Clear || spots[path[k]].Node >= 0 && spots[path[best]].Node < 0) best = k;
            Connect(path, from, best);
            Connect(path, best, to);
        }
        foreach (var e in border.Values.OrderBy(e => e.d))
        {
            var path = new List<int>();
            for (int i = e.a; i >= 0; i = spots[i].From) path.Add(i);
            path.Reverse();
            for (int i = e.b; i >= 0; i = spots[i].From) path.Add(i);
            Connect(path, 0, path.Count - 1);
        }
        layout.Waypoints = points.ToArray();
        layout.Links = links.Select(l => new Vector2Int(l.Item1, l.Item2)).ToArray();
        // players come in under the open sky, on the ground, with room about them
        var open = new List<Vector3>();
        for (int k = 0; k < at.Count; k++)
        {
            var p = points[k];
            if (spots[at[k]].Clear < 1.4f || Mathf.Max(Mathf.Abs(p.x - c.x), Mathf.Abs(p.z - c.z)) > half - 5f) continue;
            if (spawn != null && !spawn(p)) continue;
            if (Physics.Raycast(p + Vector3.up * 1.5f, Vector3.up, 60f, World.EnvMask, QueryTriggerInteraction.Ignore)) continue;
            if (Physics.Raycast(p + Vector3.down * 0.35f, Vector3.down, 14f, World.EnvMask, QueryTriggerInteraction.Ignore)) continue;   // a roof
            open.Add(p);
        }
        // spread out evenly: always the one farthest from those chosen
        var chosen = new List<Vector3>();
        while (open.Count > 0 && chosen.Count < spawns)
        {
            var next = chosen.Count == 0 ? open[0] : open.OrderByDescending(p => chosen.Min(q => (q - p).sqrMagnitude)).First();
            if (chosen.Count > 8 && chosen.Min(q => (q - next).sqrMagnitude) < 36f) break;
            chosen.Add(next);
            open.Remove(next);
        }
        layout.Spawns = chosen.ToArray();
        int up = points.Count(p => Physics.Raycast(p + Vector3.down * 0.35f, Vector3.down, 14f, World.EnvMask, QueryTriggerInteraction.Ignore));
        var second = sizes.Where((s, i) => i != main).OrderByDescending(s => s).Take(5);
        Debug.Log($"[Map] ways of {layout.Name}: {spots.Count} places felt out, {sizes[main]} joined (apart: {string.Join(", ", second)}), {points.Count} points ({up} over another floor), {links.Count} links, {chosen.Count} spawns, {watch.ElapsedMilliseconds / 1000f:0.0} s");
        if (sizes[main] < spots.Count * 0.6f) Debug.LogWarning($"[Map] ways of {layout.Name}: a large part of the map cannot be reached");
        // the larger places nobody can walk to, for the map maker
        for (int g = 0; g < sizes.Count; g++)
            if (g != main && sizes[g] > 25)
            {
                int i = Array.IndexOf(group, g);
                Debug.Log($"[Map] ways of {layout.Name}: {sizes[g]} places apart at {spots[i].P}");
            }
    }

    /// <summary>Distances over the walkable places from some of them (Dijkstra with a bucket for each half metre).</summary>
    private static void Spread(List<Spot> spots, IEnumerable<int> from, float reach, bool cover)
    {
        var open = new SortedSet<(float, int)>();
        var far = cover ? new Dictionary<int, float>() : null;
        foreach (int i in from) { if (cover) far[i] = 0f; else spots[i].Far = 0f; open.Add((0f, i)); }
        while (open.Count > 0)
        {
            var (d, i) = open.Min;
            open.Remove(open.Min);
            var s = spots[i];
            foreach (int j in s.Next)
            {
                float e = d + Vector3.Distance(s.P, spots[j].P);
                if (e > reach) continue;
                float old = cover ? (far.TryGetValue(j, out float o) ? o : 1e9f) : spots[j].Far;
                if (e >= old - 1e-4f) continue;
                open.Remove((old, j));
                if (cover) { far[j] = e; if (spots[j].Seed < 0) spots[j].Seed = s.Seed; }
                else { spots[j].Far = e; spots[j].Seed = s.Seed; spots[j].From = i; }
                open.Add((e, j));
            }
        }
    }

    /// <summary>The edge of a step, a place too near a wall: whether there is room a little to the side, and where.</summary>
    private static bool Beside(ref Vector3 p)
    {
        foreach (var (dx, dz) in Sides)
        {
            if (!Physics.Raycast(new Vector3(p.x + dx, p.y + 0.6f, p.z + dz), Vector3.down, out var hit, 1.2f, World.EnvMask, QueryTriggerInteraction.Ignore)) continue;
            if (hit.normal.y < 0.66f || !Stands(hit.point)) continue;
            p = hit.point;
            return true;
        }
        return false;
    }

    private static readonly (float, float)[] Sides = { (0.25f, 0f), (-0.25f, 0f), (0f, 0.25f), (0f, -0.25f), (0.25f, 0.25f), (-0.25f, 0.25f), (0.25f, -0.25f), (-0.25f, -0.25f) };

    private static bool Stands(Vector3 p) => !Physics.CheckCapsule(p + Vector3.up * 0.78f, p + Vector3.up * 1.52f, Body, Mask, QueryTriggerInteraction.Ignore);

    /// <summary>From one place to the one beside it: nothing between, no step higher than a man takes.</summary>
    private static bool Walk(Vector3 a, Vector3 b)
    {
        if (Physics.Linecast(a + Vector3.up * 1.0f, b + Vector3.up * 1.0f, Mask, QueryTriggerInteraction.Ignore) || Physics.Linecast(b + Vector3.up * 1.0f, a + Vector3.up * 1.0f, Mask, QueryTriggerInteraction.Ignore)) return false;
        return Along(a, b, 0.25f);
    }

    /// <summary>Whether one can walk straight from one place to another: ground all the way, no wall touched.</summary>
    private static bool Straight(Vector3 a, Vector3 b) => Vector3.Distance(a, b) < 16f && Along(a, b, 0.3f);

    private static bool Along(Vector3 a, Vector3 b, float step)
    {
        var flat = new Vector3(b.x - a.x, 0f, b.z - a.z);
        float length = flat.magnitude;
        int n = Mathf.Max(1, Mathf.CeilToInt(length / step));
        float y = a.y;
        for (int i = 1; i <= n; i++)
        {
            var p = a + flat * ((float)i / n);
            if (!Physics.Raycast(new Vector3(p.x, y + 0.75f, p.z), Vector3.down, out var hit, 1.5f, Mask, QueryTriggerInteraction.Ignore)) return false;
            if (Mathf.Abs(hit.point.y - y) > 0.48f) return false;
            y = hit.point.y;
            if (i < n && !Stands(hit.point)) return false;
        }
        return Mathf.Abs(y - b.y) < 0.5f;
    }
}
