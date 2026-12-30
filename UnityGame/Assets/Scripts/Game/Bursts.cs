using System.Collections.Generic;
using UnityEngine;

namespace UA
{
    /// <summary>
    /// The simulated explosions (Tools/fx/blast.py) in the world: a card per burst that stands on the ground, turns to
    /// the eye and shows its 64 pictures; the smoke takes the light of the place (sun or shade, day or night).
    /// </summary>
    public static class Bursts
    {
        private class Card { public Transform T; public Renderer R; public bool Dust, Flame; public float Born, Life, Size, Flip, Lean; public Color Light, Tint; public Vector3 Pos; }

        private const int Max = 14;
        private static readonly List<Card> cards = new List<Card>();
        private static Material fire, dust, flame;
        private static Mesh quad;
        private static MaterialPropertyBlock block;

        public static void Reset() { cards.Clear(); }

        private static bool Ready()
        {
            if (quad != null && fire != null && dust != null) return true;
            var shader = Shader.Find("UA/Burst");
            var a = Resources.Load<Texture2D>("Effects/Blast");
            var b = Resources.Load<Texture2D>("Effects/DustBurst");
            if (shader == null || a == null || b == null) return false;
            fire = new Material(shader) { mainTexture = a, name = "Blast" };
            dust = new Material(shader) { mainTexture = b, name = "DustBurst" };
            var f = Resources.Load<Texture2D>("Effects/Flame");
            if (f != null) flame = new Material(shader) { mainTexture = f, name = "Flame" };
            quad = new Mesh { name = "BurstCard" };
            quad.vertices = new[] { new Vector3(-0.5f, 0, 0), new Vector3(0.5f, 0, 0), new Vector3(-0.5f, 1, 0), new Vector3(0.5f, 1, 0) };
            quad.uv = new[] { new Vector2(0, 0), new Vector2(1, 0), new Vector2(0, 1), new Vector2(1, 1) };
            quad.triangles = new[] { 0, 2, 1, 2, 3, 1 };
            quad.bounds = new Bounds(new Vector3(0, 0.5f, 0), Vector3.one * 1.6f);
            block = new MaterialPropertyBlock();
            return true;
        }

        /// <summary>Something burning on for 'life' seconds: a flame 'size' metres tall that licks up, and sinks at the end.</summary>
        public static bool Burn(Transform root, Vector3 pos, float size, float life)
        {
            if (!Ready() || flame == null || !Show(root, pos, false, size, life, Color.white)) return false;
            var c = last;
            c.Flame = true;
            c.Lean = Random.Range(-4f, 4f);
            c.R.sharedMaterial = flame;
            c.R.sortingOrder = 1;
            Turn(c);
            return true;
        }

        private static Card last;

        /// <summary>A burst with its foot at pos. size: the side of its picture in metres (the cloud fills about 3/4 of it).</summary>
        public static bool Show(Transform root, Vector3 pos, bool isDust, float size, float life, Color tint)
        {
            if (!Ready()) return false;
            Card c = null;
            foreach (var x in cards) if (x.R != null && !x.R.enabled) { c = x; break; }
            if (c == null && cards.Count >= Max)
            {
                c = cards[0];
                foreach (var x in cards) if (x.Born < c.Born) c = x;
            }
            if (c == null)
            {
                var go = new GameObject("Burst");
                go.transform.SetParent(root, false);
                go.AddComponent<MeshFilter>().sharedMesh = quad;
                var r = go.AddComponent<MeshRenderer>();
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
                r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
                r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
                c = new Card { T = go.transform, R = r };
                cards.Add(c);
            }
            c.Pos = pos;
            c.Dust = isDust;
            c.Flame = false;
            last = c;
            c.Size = size;
            c.Born = Time.time;
            c.Life = life;
            c.Flip = Random.value < 0.5f ? -1f : 1f;
            c.Lean = Random.Range(-7f, 7f);
            c.Tint = tint;
            c.Light = Effects.LightAt(pos + Vector3.up * 1.5f) / 3.4f;
            c.R.sharedMaterial = isDust ? dust : fire;
            c.R.sortingOrder = isDust ? 0 : 1;
            c.R.enabled = true;
            Turn(c);
            return true;
        }

        private static void Turn(Card c)
        {
            var cam = CameraRig.I != null ? CameraRig.I.transform : Camera.main != null ? Camera.main.transform : null;
            float t = Mathf.Clamp01((Time.time - c.Born) / c.Life);
            if (t >= 1f) { c.R.enabled = false; return; }
            float frame = 63f * Mathf.Pow(t, 1f / (c.Dust ? 1.25f : 1.45f)), strong = 0f;
            if (c.Flame)
            {
                // the pictures go round, each flame from its own place in them
                float age = Time.time - c.Born;
                frame = Mathf.Repeat(age * 27f + (c.Pos.x + c.Pos.z) * 13f, 64f);
                strong = Mathf.Clamp01(age * 3f) * Mathf.Clamp01((c.Life - age) * 0.6f);
            }
            if (cam != null)
            {
                // it stands up, leaning a little to an eye above it
                var way = c.Pos + Vector3.up * (c.Size * 0.35f) - cam.position;
                way.y *= 0.45f;
                if (way.sqrMagnitude > 0.01f) c.T.rotation = Quaternion.LookRotation(way) * Quaternion.Euler(0, 0, c.Lean);
                // a step towards the eye: a wall just behind does not cut it
                c.T.position = c.Pos - way.normalized * Mathf.Min(0.35f, way.magnitude * 0.2f) - Vector3.up * (c.Size * 0.012f);
            }
            c.T.localScale = c.Flame ? new Vector3(0.75f + 0.25f * strong, 0.35f + 0.65f * strong, 1f) * c.Size : Vector3.one * c.Size;
            block.Clear();
            block.SetFloat("_Frame", frame);
            block.SetFloat("_Flip", c.Flip);
            block.SetFloat("_Loop", strong);
            block.SetFloat("_Seed", Mathf.Repeat(c.Pos.x * 0.37f + c.Pos.z * 0.53f + c.Pos.y * 0.21f, 1f));
            block.SetVector("_Light", new Vector4(c.Light.r, c.Light.g, c.Light.b, 1f));
            block.SetVector("_Tint", new Vector4(c.Tint.r, c.Tint.g, c.Tint.b, 1f));
            block.SetFloat("_Fire", 1.15f / Mathf.Max(0.3f, Skies.Exposure));
            c.R.SetPropertyBlock(block);
        }

        public static void Tick()
        {
            foreach (var c in cards)
                if (c.R != null && c.R.enabled) Turn(c);
        }
    }
}
