using System.Collections.Generic;
using UnityEngine;

namespace UA
{
    /// <summary>
    /// A wall (or a boarded-up opening) that a blast breaks into the very pieces it is cracked into: the cracks
    /// one sees on it are the seams of those pieces. Behind it is a way that was not there before. The host
    /// decides when it breaks (SessionBreaks); every machine throws the same pieces.
    /// </summary>
    public class Breakable : MonoBehaviour
    {
        public const byte Wall = 0, Boards = 1;
        /// <summary>Width, height and thickness; the foot's middle is the object's own place, z goes through it.</summary>
        public Vector3 Size = new Vector3(1.4f, 2.2f, 0.4f);
        public int Seed;
        public byte Kind;
        public bool Broken { get; private set; }
        /// <summary>The breakable things of the map in memory; the place in the list (the same on every machine) is the number sent.</summary>
        public static readonly List<Breakable> All = new List<Breakable>();
        /// <summary>Host: what boards still stand (shots wear them down).</summary>
        public float Health = 70f;

        private Renderer look;
        private Collider block;
        private Debris debris;

        private void OnEnable()
        {
            look = GetComponent<Renderer>();
            block = GetComponent<Collider>();
            All.Add(this);
            // the same order everywhere: by where they stand
            All.Sort((a, b) =>
            {
                Vector3 p = a.transform.position, q = b.transform.position;
                int c = Mathf.RoundToInt(p.x * 50f).CompareTo(Mathf.RoundToInt(q.x * 50f));
                if (c == 0) c = Mathf.RoundToInt(p.z * 50f).CompareTo(Mathf.RoundToInt(q.z * 50f));
                return c != 0 ? c : p.y.CompareTo(q.y);
            });
        }

        private void OnDisable()
        {
            All.Remove(this);
            if (debris != null) Destroy(debris.gameObject);
        }

        /// <summary>How far a point is from it (0 inside).</summary>
        public float Distance(Vector3 point)
        {
            var p = transform.InverseTransformPoint(point);
            var half = Size * 0.5f;
            p.y -= half.y;
            var d = new Vector3(Mathf.Max(0f, Mathf.Abs(p.x) - half.x), Mathf.Max(0f, Mathf.Abs(p.y) - half.y), Mathf.Max(0f, Mathf.Abs(p.z) - half.z));
            return d.magnitude;
        }

        public void Restore()
        {
            Broken = false;
            Health = 70f;
            if (look != null) look.enabled = true;
            if (block != null) block.enabled = true;
            if (debris != null) Destroy(debris.gameObject);
            debris = null;
        }

        /// <summary>Broken: gone at once (someone who joined late), or flying apart away from where the blast was.</summary>
        public void Break(bool show, Vector3 from)
        {
            if (Broken) return;
            Broken = true;
            if (look != null) look.enabled = false;
            if (block != null) block.enabled = false;
            if (!show) return;
            var mid = transform.position + Vector3.up * Size.y * 0.5f;
            var away = mid - from;
            away.y = 0f;
            away = away.sqrMagnitude > 0.01f ? away.normalized : transform.forward;
            debris = new GameObject("Debris").AddComponent<Debris>();
            debris.transform.SetParent(transform.parent, false);
            debris.Throw(this, look != null ? look.sharedMaterial : null, away);
            Effects.WallBreaks(mid, away, Size, Kind == Boards);
            Sfx.PlayAt(Kind == Boards ? "wood_break" : "wall_break", mid, 1f, Random.Range(0.92f, 1.08f));
        }

        // ---------------------------------------------------------------- the pieces

        /// <summary>The face of the wall cut into pieces, always the same for the same seed (from the foot's middle, x right, y up).</summary>
        public static List<List<Vector2>> Pieces(Vector3 size, int seed, byte kind)
        {
            var rng = new System.Random(seed);
            float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            var list = new List<List<Vector2>>();
            float w = size.x * 0.5f, h = size.y;
            if (kind == Boards)
            {
                // upright planks, each broken in two somewhere
                int n = Mathf.Max(3, Mathf.RoundToInt(size.x / 0.17f));
                for (int i = 0; i < n; i++)
                {
                    float a = -w + size.x * i / n + 0.006f, b = -w + size.x * (i + 1) / n - 0.006f;
                    float top = h - R(0f, 0.16f), cut = R(0.3f, 0.7f) * h, slant = R(-0.12f, 0.12f);
                    list.Add(new List<Vector2> { new Vector2(a, 0f), new Vector2(b, 0f), new Vector2(b, cut + slant), new Vector2(a, cut - slant) });
                    list.Add(new List<Vector2> { new Vector2(a, cut - slant), new Vector2(b, cut + slant), new Vector2(b, top), new Vector2(a, top - R(-0.03f, 0.03f)) });
                }
                return list;
            }
            list.Add(new List<Vector2> { new Vector2(-w, 0f), new Vector2(w, 0f), new Vector2(w, h), new Vector2(-w, h) });
            int want = Mathf.Clamp(Mathf.RoundToInt(size.x * size.y * 5f), 9, 18);
            for (int guard = 0; list.Count < want && guard < 60; guard++)
            {
                // the largest piece cut across near its middle, mostly across its longer side
                int big = 0;
                float most = 0f;
                for (int i = 0; i < list.Count; i++)
                {
                    float area = Area(list[i]);
                    if (area > most) { most = area; big = i; }
                }
                var poly = list[big];
                var c = Vector2.zero;
                Vector2 lo = poly[0], hi = poly[0];
                foreach (var p in poly) { c += p; lo = Vector2.Min(lo, p); hi = Vector2.Max(hi, p); }
                c /= poly.Count;
                var ext = hi - lo;
                c += new Vector2(R(-0.16f, 0.16f) * ext.x, R(-0.16f, 0.16f) * ext.y);
                float turn = (ext.x > ext.y ? 90f : 0f) + R(-38f, 38f);
                var along = new Vector2(Mathf.Cos(turn * Mathf.Deg2Rad), Mathf.Sin(turn * Mathf.Deg2Rad));
                var normal = new Vector2(-along.y, along.x);
                List<Vector2> one = Cut(poly, c, normal), two = Cut(poly, c, -normal);
                if (one.Count < 3 || two.Count < 3) continue;
                list[big] = one;
                list.Add(two);
            }
            return list;
        }

        private static float Area(List<Vector2> p)
        {
            float a = 0f;
            for (int i = 0; i < p.Count; i++) { var q = p[(i + 1) % p.Count]; a += p[i].x * q.y - q.x * p[i].y; }
            return Mathf.Abs(a) * 0.5f;
        }

        private static List<Vector2> Cut(List<Vector2> poly, Vector2 at, Vector2 n)
        {
            var r = new List<Vector2>();
            for (int i = 0; i < poly.Count; i++)
            {
                Vector2 a = poly[i], b = poly[(i + 1) % poly.Count];
                float da = Vector2.Dot(a - at, n), db = Vector2.Dot(b - at, n);
                if (da >= 0f) r.Add(a);
                if (da >= 0f != db >= 0f) r.Add(Vector2.Lerp(a, b, da / (da - db)));
            }
            return r;
        }

        private class Parts
        {
            public readonly List<Vector3> V = new List<Vector3>(), N = new List<Vector3>();
            public readonly List<Vector4> T = new List<Vector4>();
            public readonly List<Vector2> U = new List<Vector2>();
            public readonly List<Color32> C = new List<Color32>();
            public readonly List<int> I = new List<int>();

            public int Add(Vector3 v, Vector3 n, Vector3 t, Vector2 u, Color32 c)
            {
                V.Add(v); N.Add(n); T.Add(new Vector4(t.x, t.y, t.z, -1f)); U.Add(u); C.Add(c);
                return V.Count - 1;
            }

            public Mesh Make(string name)
            {
                var m = new Mesh { name = name };
                m.SetVertices(V); m.SetNormals(N); m.SetTangents(T); m.SetUVs(0, U); m.SetColors(C); m.SetTriangles(I, 0);
                m.RecalculateBounds();
                return m;
            }
        }

        // what the wall's material makes of the corner colours (Layers.shader): how much plaster is gone, soot, open to the light, dust
        private static readonly Color32 Sound = new Color32(40, 10, 255, 30), Seam = new Color32(235, 90, 120, 0), Inside = new Color32(255, 40, 190, 60);

        /// <summary>One piece: its two faces with the plaster chipped off along the seams, and the broken sides between them.</summary>
        private static void Add(Parts p, List<Vector2> poly, float thick, Vector2 origin, byte kind)
        {
            int n = poly.Count;
            var mid = Vector2.zero;
            foreach (var q in poly) mid += q;
            mid /= n;
            float seam = kind == Boards ? 0.008f : 0.045f;
            bool clockwise = Signed(poly) < 0f;
            for (int f = 0; f < 2; f++)
            {
                float z = f == 0 ? -thick * 0.5f : thick * 0.5f;
                var normal = new Vector3(0f, 0f, f == 0 ? -1f : 1f);
                var tangent = new Vector3(f == 0 ? 1f : -1f, 0f, 0f);
                var outer = new int[n];
                var inner = new int[n];
                for (int i = 0; i < n; i++)
                {
                    var q = poly[i];
                    var toMid = mid - q;
                    var s = q + toMid.normalized * Mathf.Min(seam * 1.6f, toMid.magnitude * 0.5f);
                    var uo = f == 0 ? q : new Vector2(-q.x + 3.7f, q.y);
                    var ui = f == 0 ? s : new Vector2(-s.x + 3.7f, s.y);
                    // the seam lies a little deeper than the face
                    float sink = kind == Boards ? 0f : 0.016f;
                    outer[i] = p.Add(new Vector3(q.x - origin.x, q.y - origin.y, z - normal.z * sink), normal, tangent, uo, kind == Boards ? Sound : Seam);
                    inner[i] = p.Add(new Vector3(s.x - origin.x, s.y - origin.y, z), normal, tangent, ui, Sound);
                }
                bool flip = f == 0 == clockwise;
                void Tri(int a, int b, int c) { p.I.Add(a); if (flip) { p.I.Add(b); p.I.Add(c); } else { p.I.Add(c); p.I.Add(b); } }
                for (int i = 1; i < n - 1; i++) Tri(inner[0], inner[i], inner[i + 1]);
                for (int i = 0; i < n; i++)
                {
                    int j = (i + 1) % n;
                    Tri(outer[i], outer[j], inner[j]);
                    Tri(outer[i], inner[j], inner[i]);
                }
            }
            for (int i = 0; i < n; i++)
            {
                Vector2 a = poly[i], b = poly[(i + 1) % n], d = (b - a).normalized;
                var out2 = clockwise ? new Vector2(-d.y, d.x) : new Vector2(d.y, -d.x);
                var normal = new Vector3(out2.x, out2.y, 0f);
                var tangent = new Vector3(d.x, d.y, 0f);
                float len = (b - a).magnitude, h = thick * 0.5f;
                int k = p.Add(new Vector3(a.x - origin.x, a.y - origin.y, -h), normal, tangent, new Vector2(0f, 0f), Inside);
                p.Add(new Vector3(b.x - origin.x, b.y - origin.y, -h), normal, tangent, new Vector2(len, 0f), Inside);
                p.Add(new Vector3(b.x - origin.x, b.y - origin.y, h), normal, tangent, new Vector2(len, thick), Inside);
                p.Add(new Vector3(a.x - origin.x, a.y - origin.y, h), normal, tangent, new Vector2(0f, thick), Inside);
                if (clockwise) p.I.AddRange(new[] { k, k + 2, k + 1, k, k + 3, k + 2 });
                else p.I.AddRange(new[] { k, k + 1, k + 2, k, k + 2, k + 3 });
            }
        }

        private static float Signed(List<Vector2> p)
        {
            float a = 0f;
            for (int i = 0; i < p.Count; i++) { var q = p[(i + 1) % p.Count]; a += p[i].x * q.y - q.x * p[i].y; }
            return a;
        }

        /// <summary>The whole wall as it stands (made when the map is built).</summary>
        public static Mesh Whole(Vector3 size, int seed, byte kind)
        {
            var p = new Parts();
            foreach (var poly in Pieces(size, seed, kind)) Add(p, poly, size.z, Vector2.zero, kind);
            return p.Make("Breakable");
        }

        /// <summary>One piece of it, round its own middle.</summary>
        public static Mesh Piece(List<Vector2> poly, float thick, byte kind, out Vector3 middle)
        {
            var c = Vector2.zero;
            foreach (var q in poly) c += q;
            c /= poly.Count;
            middle = new Vector3(c.x, c.y, 0f);
            var p = new Parts();
            Add(p, poly, thick, c, kind);
            return p.Make("Piece");
        }
    }

    /// <summary>
    /// The pieces of a broken wall: thrown, falling, tumbling, coming to rest on what is below them, then left
    /// lying there as one heap (one picture to draw). Moved by hand: a few rays a frame instead of a physics body each.
    /// </summary>
    public class Debris : MonoBehaviour
    {
        private class Bit { public Transform T; public Vector3 V, Spin; public float Rest, Low; public bool Down; }
        private readonly List<Bit> bits = new List<Bit>();
        private Material material;
        private float since;
        private bool heaped;

        public void Throw(Breakable b, Material m, Vector3 away)
        {
            material = m;
            since = Time.time;
            foreach (var poly in Breakable.Pieces(b.Size, b.Seed, b.Kind))
            {
                var mesh = Breakable.Piece(poly, b.Size.z, b.Kind, out var mid);
                var go = new GameObject("Piece");
                go.transform.SetParent(transform, false);
                go.transform.SetPositionAndRotation(b.transform.TransformPoint(mid), b.transform.rotation);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                var r = go.AddComponent<MeshRenderer>();
                r.sharedMaterial = m;
                r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
                // the lower ones are held back by their weight; the middle ones fly furthest
                float high = mid.y / b.Size.y;
                float push = Random.Range(2.2f, 5.2f) * (b.Kind == Breakable.Boards ? 1.35f : 1f) * Mathf.Lerp(0.55f, 1.1f, Mathf.Sin(high * Mathf.PI));
                bits.Add(new Bit
                {
                    T = go.transform,
                    V = away * push + Vector3.up * Random.Range(0.4f, 3.2f) + Random.insideUnitSphere * 1.3f,
                    Spin = Random.onUnitSphere * Random.Range(90f, 420f),
                    Rest = 0f, Low = Mathf.Min(mesh.bounds.extents.x, mesh.bounds.extents.y, mesh.bounds.extents.z) + 0.02f,
                });
            }
        }

        private void Update()
        {
            if (heaped) return;
            float dt = Mathf.Min(Time.deltaTime, 0.05f);
            bool all = true;
            foreach (var b in bits)
            {
                if (b.Down) continue;
                all = false;
                b.V += Vector3.down * (14f * dt);
                var step = b.V * dt;
                var from = b.T.position;
                if (step.sqrMagnitude > 1e-8f && Physics.Raycast(from, step.normalized, out var hit, step.magnitude + b.Low, World.EnvMask, QueryTriggerInteraction.Ignore))
                {
                    b.T.position = hit.point + hit.normal * b.Low;
                    float into = Vector3.Dot(b.V, hit.normal);
                    // most of the fall is spent; what is left slides and rolls a little
                    b.V = (b.V - hit.normal * into) * 0.45f - hit.normal * into * 0.18f;
                    b.Spin *= 0.4f;
                    if (hit.normal.y > 0.5f && b.V.sqrMagnitude < 0.9f)
                    {
                        // it comes to lie on its broad side
                        var face = b.T.forward;
                        var flat = Quaternion.FromToRotation(Vector3.Dot(face, hit.normal) < 0f ? -face : face, hit.normal);
                        b.T.rotation = Quaternion.Slerp(b.T.rotation, flat * b.T.rotation, 0.55f);
                        if (++b.Rest > 3) b.Down = true;
                    }
                }
                else
                {
                    b.T.position = from + step;
                    b.T.rotation = Quaternion.AngleAxis(b.Spin.magnitude * dt, b.Spin.normalized) * b.T.rotation;
                }
            }
            if (!all && Time.time - since < 6f) return;
            Heap();
        }

        /// <summary>At rest: one mesh of all the pieces.</summary>
        private void Heap()
        {
            heaped = true;
            var parts = new List<CombineInstance>();
            foreach (var b in bits)
                if (b.T.position.y > -500f) parts.Add(new CombineInstance { mesh = b.T.GetComponent<MeshFilter>().sharedMesh, transform = b.T.localToWorldMatrix });
            var mesh = new Mesh { name = "Heap" };
            mesh.CombineMeshes(parts.ToArray(), true, true);
            foreach (var b in bits) { Destroy(b.T.GetComponent<MeshFilter>().sharedMesh); Destroy(b.T.gameObject); }
            bits.Clear();
            transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = gameObject.AddComponent<MeshRenderer>();
            r.sharedMaterial = material;
            r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
        }

        private void OnDestroy()
        {
            foreach (var b in bits) if (b.T != null) Destroy(b.T.GetComponent<MeshFilter>().sharedMesh);
            var own = GetComponent<MeshFilter>();
            if (own != null) Destroy(own.sharedMesh);
        }
    }
}
