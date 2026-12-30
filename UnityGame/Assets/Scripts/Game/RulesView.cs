using System.Collections.Generic;
using UnityEngine;

namespace UA
{
    /// <summary>
    /// What the rules of the match put into the world, as every machine sees it from Session's state: the three
    /// zones of DOMINATION (a circle on the ground, a flag that comes down as the zone is lost and goes up in the
    /// colour of who takes it, a soft beam to find it by), the burning ring of LAST STAND, and the air strikes
    /// (red smoke on the place, a jet over the roofs, its bombs falling; the blasts themselves come from the host).
    /// </summary>
    public class RulesView : MonoBehaviour
    {
        // ---------------------------------------------------------------- shared pieces

        private static Material flagMat, poleMat, glowMat, ringMat, bombMat;
        private static Mesh poleMesh, beamMesh, wallMesh;

        private static Material Glow()
        {
            if (glowMat == null)
            {
                glowMat = new Material(Shader.Find("Legacy Shaders/Particles/Additive")) { name = "RulesGlow" };
                var t = new Texture2D(1, 1, TextureFormat.RGBA32, false);
                t.SetPixel(0, 0, Color.white);
                t.Apply();
                glowMat.mainTexture = t;
                glowMat.SetColor("_TintColor", new Color(0.5f, 0.5f, 0.5f, 0.5f));
            }
            return glowMat;
        }

        private static MeshRenderer Show(Transform parent, string name, Mesh mesh, Material material, bool shadow = false)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = shadow ? UnityEngine.Rendering.ShadowCastingMode.On : UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = shadow;
            r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
            return r;
        }

        /// <summary>A tube round the y axis: radius 1, from 0 to 1 (u once round, v up); alpha of the corners from foot to top.</summary>
        private static Mesh Tube(string name, int around, int up, System.Func<float, Color> colour)
        {
            var v = new List<Vector3>();
            var u = new List<Vector2>();
            var c = new List<Color>();
            var t = new List<int>();
            for (int y = 0; y <= up; y++)
                for (int i = 0; i <= around; i++)
                {
                    float a = i / (float)around * Mathf.PI * 2f, h = y / (float)up;
                    v.Add(new Vector3(Mathf.Cos(a), h, Mathf.Sin(a)));
                    u.Add(new Vector2(i / (float)around, h));
                    c.Add(colour(h));
                }
            for (int y = 0; y < up; y++)
                for (int i = 0; i < around; i++)
                {
                    int k = y * (around + 1) + i, n = k + around + 1;
                    t.AddRange(new[] { k, n, k + 1, k + 1, n, n + 1 });
                }
            var m = new Mesh { name = name };
            m.SetVertices(v); m.SetUVs(0, u); m.SetColors(c); m.SetTriangles(t, 0);
            m.RecalculateNormals();
            m.RecalculateBounds();
            return m;
        }

        // ---------------------------------------------------------------- the zones

        private class Zone
        {
            public Transform Root;
            public Vector3 Pos;
            public MeshRenderer Circle, Beam, Cloth;
            public Mesh ClothMesh, CircleMesh;
            public MaterialPropertyBlock Paint = new MaterialPropertyBlock();
            public float Height;
            public Color Colour = Color.white;
            public short Shown = -1;
        }

        private readonly List<Zone> zones = new List<Zone>();
        private const float PoleHeight = 6.4f;
        private const int FlagX = 10, FlagY = 5;
        private static readonly Vector3[] cloth = new Vector3[(FlagX + 1) * (FlagY + 1)], clothN = new Vector3[(FlagX + 1) * (FlagY + 1)];

        private Zone MakeZone(Vector3 pos)
        {
            if (flagMat == null)
            {
                flagMat = new Material(Shader.Find("UA/Surface")) { color = Color.white, name = "Flag" };
                flagMat.SetFloat("_Cull", 0f);
                flagMat.SetFloat("_Glossiness", 0.12f);
                poleMat = new Material(Shader.Find("UA/Surface")) { color = new Color(0.42f, 0.43f, 0.45f), name = "FlagPole" };
                poleMat.SetFloat("_Glossiness", 0.45f);
                poleMat.SetFloat("_Metallic", 0.5f);
                poleMesh = Tube("Pole", 8, 1, _ => Color.white);
                beamMesh = Tube("Beam", 20, 6, h => new Color(1f, 1f, 1f, Mathf.Pow(1f - h, 1.6f) * 0.34f));
            }
            var z = new Zone { Pos = pos, Root = new GameObject("Zone").transform };
            z.Root.SetParent(transform, false);
            z.Root.position = pos;
            var pole = Show(z.Root, "Pole", poleMesh, poleMat, true);
            pole.transform.localScale = new Vector3(0.05f, PoleHeight + 0.4f, 0.05f);
            z.Beam = Show(z.Root, "Beam", beamMesh, Glow());
            z.Beam.transform.localScale = new Vector3(0.55f, 34f, 0.55f);
            // the circle lies on the ground as it goes, however uneven
            z.CircleMesh = CircleOn(pos);
            z.Circle = Show(z.Root, "Circle", z.CircleMesh, Glow());
            // the cloth, waved by hand
            z.ClothMesh = new Mesh { name = "Cloth" };
            z.ClothMesh.MarkDynamic();
            var uv = new Vector2[cloth.Length];
            var tri = new List<int>();
            for (int y = 0; y <= FlagY; y++)
                for (int x = 0; x <= FlagX; x++)
                {
                    uv[y * (FlagX + 1) + x] = new Vector2(x / (float)FlagX, y / (float)FlagY);
                    if (x == FlagX || y == FlagY) continue;
                    int k = y * (FlagX + 1) + x, n = k + FlagX + 1;
                    tri.AddRange(new[] { k, n, k + 1, k + 1, n, n + 1 });
                }
            Wave(0f, 0f);
            z.ClothMesh.vertices = cloth;
            z.ClothMesh.normals = clothN;
            z.ClothMesh.uv = uv;
            z.ClothMesh.SetTriangles(tri, 0);
            z.ClothMesh.bounds = new Bounds(new Vector3(0.9f, 0.5f, 0f), new Vector3(2.4f, 1.8f, 2.4f));
            z.Cloth = Show(z.Root, "Cloth", z.ClothMesh, flagMat, true);
            return z;
        }

        /// <summary>A line 30 cm wide round the zone, each piece laid on what is under it.</summary>
        private static Mesh CircleOn(Vector3 pos)
        {
            const int n = 72;
            var v = new List<Vector3>();
            var u = new List<Vector2>();
            var c = new List<Color>();
            var t = new List<int>();
            float last = 0f;
            for (int i = 0; i <= n; i++)
            {
                float a = i / (float)n * Mathf.PI * 2f;
                var dir = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                for (int k = 0; k < 3; k++)
                {
                    var p = dir * (Rules.ZoneRadius - 0.55f + k * 0.275f);
                    float y = last;
                    if (Physics.Raycast(pos + p + Vector3.up * 2.6f, Vector3.down, out var hit, 6f, World.EnvMask, QueryTriggerInteraction.Ignore)) y = hit.point.y - pos.y;
                    last = y;
                    v.Add(new Vector3(p.x, y + 0.05f, p.z));
                    u.Add(new Vector2(k * 0.5f, i / (float)n));
                    // bright outside, fading inwards; dashed
                    c.Add(new Color(1f, 1f, 1f, k == 2 ? 0.95f : k == 1 ? 0.6f : 0f));
                }
                if (i == n) break;
                int b = i * 3;
                for (int k = 0; k < 2; k++) t.AddRange(new[] { b + k, b + k + 3, b + k + 1, b + k + 1, b + k + 3, b + k + 4, b + k, b + k + 1, b + k + 3, b + k + 1, b + k + 4, b + k + 3 });
            }
            var m = new Mesh { name = "ZoneCircle" };
            m.SetVertices(v); m.SetUVs(0, u); m.SetColors(c); m.SetTriangles(t, 0);
            m.RecalculateBounds();
            return m;
        }

        private static void Wave(float now, float seed)
        {
            const float w = 1.75f, h = 1.05f;
            for (int y = 0; y <= FlagY; y++)
                for (int x = 0; x <= FlagX; x++)
                {
                    float s = x / (float)FlagX, v = y / (float)FlagY;
                    float phase = now * 6.2f - s * 5.4f + v * 0.7f + seed;
                    float amp = 0.16f * s;
                    int k = y * (FlagX + 1) + x;
                    cloth[k] = new Vector3(0.05f + s * w * (1f - 0.05f * Mathf.Sin(phase * 0.5f)), v * h - 0.16f * s * s + 0.03f * Mathf.Sin(phase * 1.3f) * s, amp * Mathf.Sin(phase));
                    clothN[k] = new Vector3(amp * 5.4f / w * Mathf.Cos(phase), 0f, 1f).normalized;
                }
        }

        private void Zones(Session s, float now, float dt)
        {
            while (zones.Count > s.Zones.Count) { Drop(zones[zones.Count - 1]); zones.RemoveAt(zones.Count - 1); }
            var cam = CameraRig.I != null ? CameraRig.I.transform.position : Vector3.zero;
            for (int i = 0; i < s.Zones.Count; i++)
            {
                var state = s.Zones[i];
                if (i >= zones.Count) zones.Add(MakeZone(state.Pos));
                else if ((zones[i].Pos - state.Pos).sqrMagnitude > 0.05f) { Drop(zones[i]); zones[i] = MakeZone(state.Pos); }
                var z = zones[i];
                // a held zone's flag stands at the top and sinks as it is lost; nobody's rises with whoever is taking it
                short side = state.Owner != 0 ? state.Owner : state.Taker;
                float wanted = state.Owner != 0 ? 1f - 0.85f * state.Progress : 0.15f + 0.85f * state.Progress;
                if (side == 0) wanted = 0.15f;
                if (side != z.Shown)
                {
                    if (state.Owner != 0 && z.Shown != 0) z.Height = Mathf.Min(z.Height, 0.3f);
                    z.Shown = side;
                }
                z.Height = Mathf.MoveTowards(z.Height, wanted, dt * 0.7f);
                var colour = s.SideColor(side);
                z.Colour = Color.Lerp(z.Colour, colour, 1f - Mathf.Exp(-8f * dt));
                z.Cloth.transform.localPosition = new Vector3(0f, 0.5f + z.Height * (PoleHeight - 1.7f), 0f);
                float pulse = state.Contested ? 0.55f + 0.45f * Mathf.Abs(Mathf.Sin(now * 5f)) : 1f;
                z.Paint.Clear();
                z.Paint.SetColor("_Color", z.Colour * 0.85f);
                z.Cloth.SetPropertyBlock(z.Paint);
                var glow = z.Colour * 0.42f * pulse;
                glow.a = 0.5f;
                z.Paint.Clear();
                z.Paint.SetColor("_TintColor", glow);
                z.Circle.SetPropertyBlock(z.Paint);
                glow *= 0.55f;
                glow.a = 0.5f;
                z.Paint.SetColor("_TintColor", glow);
                z.Beam.SetPropertyBlock(z.Paint);
                if ((cam - z.Pos).sqrMagnitude < 90f * 90f && z.Cloth.isVisible)
                {
                    Wave(now, i * 2.1f);
                    z.ClothMesh.vertices = cloth;
                    z.ClothMesh.normals = clothN;
                }
            }
        }

        private static void Drop(Zone z)
        {
            Destroy(z.ClothMesh);
            Destroy(z.CircleMesh);
            Destroy(z.Root.gameObject);
        }

        // ---------------------------------------------------------------- the ring

        private MeshRenderer wall;
        private const float WallDepth = 26f, WallHeight = 34f;

        private void RingWall(Session s, float now)
        {
            if (!s.Ring.On)
            {
                if (wall != null && wall.gameObject.activeSelf) wall.gameObject.SetActive(false);
                return;
            }
            if (wall == null)
            {
                var shader = Shader.Find("UA/Ring");
                if (shader == null) return;
                if (ringMat == null) ringMat = new Material(shader) { mainTexture = Noise(), name = "RingFire" };
                if (wallMesh == null)
                {
                    wallMesh = Tube("RingWall", 96, 4, _ => Color.white);
                    wallMesh.bounds = new Bounds(new Vector3(0, 0.5f, 0), new Vector3(2f, 1f, 2f));
                }
                wall = Show(transform, "Ring", wallMesh, ringMat);
            }
            if (!wall.gameObject.activeSelf) wall.gameObject.SetActive(true);
            var c = s.Ring.Center(now);
            float r = Mathf.Max(0.05f, s.Ring.Radius(now));
            // the ground of the map near the eye: the wall burns up from there
            float foot = CameraRig.I != null && CameraRig.I.Target != null ? CameraRig.I.Target.transform.position.y - 1f : c.y;
            this.foot = Mathf.Abs(foot - this.foot) > 30f ? foot : Mathf.Lerp(this.foot, foot, 1f - Mathf.Exp(-1.2f * Time.unscaledDeltaTime));
            wall.transform.position = new Vector3(c.x, this.foot - WallDepth, c.z);
            wall.transform.localScale = new Vector3(r, WallDepth + WallHeight, r);
            ringMat.SetFloat("_Radius", r);
            ringMat.SetFloat("_Foot", this.foot);
            ringMat.SetFloat("_Height", WallHeight);
        }
        private float foot;

        /// <summary>Soft noise that repeats, 64 x 64.</summary>
        private static Texture2D Noise()
        {
            const int n = 64;
            var rng = new System.Random(7);
            var t = new Texture2D(n, n, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Repeat, name = "RingNoise" };
            var sum = new float[n * n];
            float total = 0f, amp = 1f;
            foreach (int cells in new[] { 4, 8, 16, 32 })
            {
                var g = new float[cells * cells];
                for (int i = 0; i < g.Length; i++) g[i] = (float)rng.NextDouble();
                for (int y = 0; y < n; y++)
                    for (int x = 0; x < n; x++)
                    {
                        float fx = x * cells / (float)n, fy = y * cells / (float)n;
                        int x0 = (int)fx, y0 = (int)fy;
                        float a = Mathf.SmoothStep(0, 1, fx - x0), b = Mathf.SmoothStep(0, 1, fy - y0);
                        float G(int i, int j) => g[(j % cells) * cells + i % cells];
                        sum[y * n + x] += amp * Mathf.Lerp(Mathf.Lerp(G(x0, y0), G(x0 + 1, y0), a), Mathf.Lerp(G(x0, y0 + 1), G(x0 + 1, y0 + 1), a), b);
                    }
                total += amp;
                amp *= 0.55f;
            }
            var px = new Color32[n * n];
            for (int i = 0; i < px.Length; i++)
            {
                byte v = (byte)Mathf.Clamp((sum[i] / total - 0.5f) * 1.8f * 255f + 128f, 0f, 255f);
                px[i] = new Color32(v, v, v, 255);
            }
            t.SetPixels32(px);
            t.Apply(true);
            return t;
        }

        // ---------------------------------------------------------------- air strikes

        private class Strike { public GameObject Jet; public ParticleSystem Smoke; public Transform[] Bombs; public bool Roared; public float Ground; }
        private readonly Dictionary<ushort, Strike> strikes = new Dictionary<ushort, Strike>();
        private const float JetSpeed = 170f, JetHeight = 58f, BombFall = 1.05f;

        private void AirStrikes(Session s, float now)
        {
            if (strikes.Count > 0)
                foreach (var id in new List<ushort>(strikes.Keys))
                    if (!s.Strikes.Exists(x => x.Id == id)) { Remove(strikes[id]); strikes.Remove(id); }
            foreach (var x in s.Strikes)
            {
                if (!strikes.TryGetValue(x.Id, out var v)) strikes[x.Id] = v = MakeStrike(x);
                float t = now - x.At;
                var dir = Quaternion.Euler(0f, x.Heading, 0f) * Vector3.forward;
                bool on = t > -3.2f && t < 3.4f;
                if (v.Jet.activeSelf != on) v.Jet.SetActive(on);
                if (on)
                {
                    // low and level over the place just before its bombs land, then pulling up and rolling away
                    float up = Mathf.Max(0f, t);
                    var p = x.Pos + dir * (JetSpeed * (t + 0.55f)) + Vector3.up * (JetHeight + 9f * up * up);
                    v.Jet.transform.SetPositionAndRotation(p, Quaternion.LookRotation((dir * JetSpeed + Vector3.up * 18f * up).normalized) * Quaternion.Euler(0f, 0f, -34f * Mathf.SmoothStep(0f, 1f, up / 1.6f)));
                }
                if (!v.Roared && t > -1.8f)
                {
                    v.Roared = true;
                    if (t < 1f) Sfx.PlayAt("jet", x.Pos + Vector3.up * 20f, 1f, 1f, false);
                }
                for (int i = 0; i < v.Bombs.Length; i++)
                {
                    float land = i * Rules.StrikeStep, k = (t - land + BombFall) / BombFall;
                    bool falling = k > 0f && k < 1f;
                    var b = v.Bombs[i];
                    if (b.gameObject.activeSelf != falling) b.gameObject.SetActive(falling);
                    if (!falling) continue;
                    var to = Session.BombAt(x, i);
                    b.position = to - dir * (16f * (1f - k)) + Vector3.up * (JetHeight * (1f - k * k));
                    b.rotation = Quaternion.LookRotation(dir * 16f + Vector3.down * (JetHeight * 2f * k + 1f)) * Quaternion.Euler(90f, 0f, 0f);
                }
                if (t > 0.6f && v.Smoke.isEmitting) v.Smoke.Stop(true, ParticleSystemStopBehavior.StopEmitting);
            }
        }

        private Strike MakeStrike(StrikeState x)
        {
            var v = new Strike { Jet = AirDropView.Load("Jet") };
            v.Jet.transform.SetParent(transform, false);
            v.Jet.SetActive(false);
            foreach (var r in v.Jet.GetComponentsInChildren<Renderer>(true)) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            v.Smoke = AirDropView.Smoke(transform);
            v.Smoke.transform.position = x.Pos + Vector3.up * 0.1f;
            v.Smoke.Play();
            if (bombMat == null) bombMat = new Material(Shader.Find("UA/Surface")) { color = new Color(0.16f, 0.18f, 0.13f), name = "Bomb" };
            v.Bombs = new Transform[Rules.StrikeBombs];
            for (int i = 0; i < v.Bombs.Length; i++)
            {
                var b = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                Destroy(b.GetComponent<Collider>());
                b.name = "Bomb";
                b.transform.SetParent(transform, false);
                b.transform.localScale = new Vector3(0.34f, 0.85f, 0.34f);
                var r = b.GetComponent<Renderer>();
                r.sharedMaterial = bombMat;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                b.SetActive(false);
                v.Bombs[i] = b.transform;
            }
            return v;
        }

        private static void Remove(Strike v)
        {
            if (v.Jet != null) Destroy(v.Jet);
            if (v.Smoke != null) Destroy(v.Smoke.gameObject, 6f);
            foreach (var b in v.Bombs) if (b != null) Destroy(b.gameObject);
        }

        private void Update()
        {
            var s = Session.I;
            if (s == null) return;
            float now = Time.unscaledTime, dt = Mathf.Min(Time.unscaledDeltaTime, 0.1f);
            if (World.I == null || !World.I.MapReady) return;
            Zones(s, now, dt);
            RingWall(s, now);
            AirStrikes(s, now);
        }

        private void OnDisable()
        {
            foreach (var z in zones) Drop(z);
            zones.Clear();
            foreach (var x in strikes.Values) Remove(x);
            strikes.Clear();
            if (wall != null) Destroy(wall.gameObject);
        }
    }
}
