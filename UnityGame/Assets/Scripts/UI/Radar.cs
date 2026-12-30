using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace UA
{
    /// <summary>A thick circle in the units of its parent, and the haze outside it (the ring of LAST STAND on the radar).</summary>
    public class RadarRing : MaskableGraphic
    {
        public float Radius = 10f, Line = 4f, Haze = 0f;

        public void Set(float radius)
        {
            if (Mathf.Abs(radius - Radius) < 0.4f) return;
            Radius = radius;
            SetVerticesDirty();
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            const int n = 72;
            Color32 line = color, haze = new Color(color.r, color.g, color.b, color.a * 0.3f);
            var far = Haze > 0f ? Haze : 0f;
            for (int i = 0; i <= n; i++)
            {
                float a = i / (float)n * Mathf.PI * 2f;
                var d = new Vector2(Mathf.Cos(a), Mathf.Sin(a));
                vh.AddVert(d * Mathf.Max(0f, Radius - Line * 0.5f), line, Vector2.zero);
                vh.AddVert(d * (Radius + Line * 0.5f), line, Vector2.zero);
                vh.AddVert(d * (Radius + Line * 0.5f), haze, Vector2.zero);
                vh.AddVert(d * (Radius + Line * 0.5f + far), haze, Vector2.zero);
                if (i == n) break;
                int k = i * 4;
                vh.AddTriangle(k, k + 1, k + 4); vh.AddTriangle(k + 1, k + 5, k + 4);
                if (far > 0f) { vh.AddTriangle(k + 2, k + 3, k + 6); vh.AddTriangle(k + 3, k + 7, k + 6); }
            }
        }
    }

    /// <summary>
    /// The radar at the top left: a picture of the map from above, taken once when the match begins, turning with
    /// the player; team mates always, enemies while they shoot (or all of them, for a side that has the radar
    /// reward), the zones, the supply drops, the ring and the air strikes.
    /// </summary>
    public class Radar
    {
        public const float Size = 226f, Reach = 46f;   // across on the screen, metres from the middle to the rim
        private const float Px = Size * 0.5f / Reach;

        public readonly RectTransform Root;
        private readonly RectTransform turning, map;
        private readonly RawImage picture;
        private readonly RadarRing ring;
        private readonly Image rim, sweep;
        private readonly List<Image> dots = new List<Image>();
        private readonly List<(Image back, Text letter)> marks = new List<(Image, Text)>();
        private readonly Dictionary<byte, float> heard = new Dictionary<byte, float>();
        private int used, usedMarks;
        private Texture2D shot;
        private string shotOf = "";
        private Vector3 middle;
        private float yaw;
        private Vector3 eye;

        public Radar(Transform parent)
        {
            Root = UIKit.Node(parent, "Radar").At(0f, 1f, 20f, -200f, Size, Size, 0f, 1f);
            var disc = UIKit.Img(Root, new Color(0.05f, 0.07f, 0.08f, 0.62f), UIKit.Circle);
            disc.rectTransform.Fill();
            disc.gameObject.AddComponent<Mask>().showMaskGraphic = true;
            turning = UIKit.Node(disc.transform, "Turning").At(0.5f, 0.5f, 0, 0, 0, 0);
            map = UIKit.Node(turning, "Map").At(0.5f, 0.5f, 0, 0, 0, 0);
            picture = UIKit.Node(map, "Picture").gameObject.AddComponent<RawImage>();
            picture.raycastTarget = false;
            picture.color = new Color(0.78f, 0.84f, 0.86f, 0.8f);
            picture.enabled = false;
            ring = UIKit.Node(map, "Ring").gameObject.AddComponent<RadarRing>();
            ring.raycastTarget = false;
            ring.color = new Color(1f, 0.45f, 0.1f, 0.95f);
            ring.Haze = 1200f;
            ring.rectTransform.sizeDelta = Vector2.zero;
            sweep = UIKit.Img(disc.transform, new Color(1f, 0.35f, 0.25f, 0f), UIKit.Circle);
            sweep.rectTransform.Fill();
            rim = UIKit.Img(Root, new Color(1f, 1f, 1f, 0.4f), UIKit.Ring);
            rim.rectTransform.Fill(-2f);
            for (int i = 0; i < 3; i++)
            {
                var b = UIKit.Img(Root, Color.white, UIKit.Circle);
                b.rectTransform.sizeDelta = new Vector2(30, 30);
                var t = UIKit.Txt(b.transform, "", 21, TextAnchor.MiddleCenter, Color.black);
                t.fontStyle = FontStyle.Bold;
                t.rectTransform.Fill();
                marks.Add((b, t));
            }
            var me = UIKit.IconImage(Root, "expand_less", 34, new Color(1f, 0.78f, 0.25f));
            me.gameObject.AddComponent<Outline>().effectColor = new Color(0, 0, 0, 0.8f);
            me.rectTransform.At(0.5f, 0.5f, 0, 2, 34, 34);
        }

        public void Destroy() { if (shot != null) Object.Destroy(shot); }

        private Vector2 At(Vector3 p) => Quaternion.Euler(0, 0, yaw) * new Vector2(p.x - eye.x, p.z - eye.z) * Px;

        private void Dot(Vector3 p, Color c, float size, bool hold = false)
        {
            var at = At(p);
            float rim = Size * 0.5f - 7f;
            if (at.magnitude > rim)
            {
                if (!hold) return;
                at = at.normalized * rim;
            }
            if (used >= dots.Count)
            {
                var d = UIKit.Img(Root, Color.white, UIKit.Circle);
                d.gameObject.AddComponent<Outline>().effectColor = new Color(0, 0, 0, 0.7f);
                dots.Add(d);
            }
            var dot = dots[used++];
            dot.enabled = true;
            dot.color = c;
            dot.rectTransform.At(0.5f, 0.5f, at.x, at.y, size, size);
        }

        public void Update(Session s, PlayerState me, float now)
        {
            var target = CameraRig.I != null ? CameraRig.I.Target : null;
            bool show = s.InMatch && target != null && World.I != null && World.I.MapReady && me != null;
            if (Root.gameObject.activeSelf != show) Root.gameObject.SetActive(show);
            if (!show) return;
            TakePicture(s);
            eye = target.transform.position;
            yaw = CameraRig.I.Yaw;
            turning.localRotation = Quaternion.Euler(0, 0, yaw);
            map.anchoredPosition = new Vector2(middle.x - eye.x, middle.z - eye.z) * Px;

            bool scanned = s.Scanned(me);
            // the reward's sweep: a red breath every second
            sweep.color = new Color(1f, 0.3f, 0.2f, scanned ? 0.16f * Mathf.Repeat(1f - now, 1f) : 0f);
            rim.color = scanned ? new Color(1f, 0.4f, 0.3f, 0.9f) : new Color(1f, 1f, 1f, 0.4f);

            ring.enabled = s.Ring.On;
            if (s.Ring.On)
            {
                var c = s.Ring.Center(now);
                ring.rectTransform.anchoredPosition = new Vector2(c.x - middle.x, c.z - middle.z) * Px;
                ring.Set(s.Ring.Radius(now) * Px);
            }

            used = usedMarks = 0;
            foreach (var agent in World.I.Agents.Values)
            {
                if (agent == null || agent.State == null || agent.State.Id == me.Id || !agent.State.Alive) continue;
                var p = agent.State;
                if (!World.I.IsEnemy(me, p, s)) { Dot(agent.transform.position, new Color(0.35f, 0.75f, 1f), 14f, true); continue; }
                if (agent.Firing) heard[p.Id] = now;
                float since = heard.TryGetValue(p.Id, out float at) ? now - at : 99f;
                float a = scanned ? 1f : Mathf.Clamp01(1.6f - since);
                if (a > 0.02f) Dot(agent.transform.position, new Color(1f, 0.25f, 0.18f, a), 15f);
            }
            if (s.Advanced)
                foreach (var d in s.Drops) if (!d.Opened) Dot(d.Pos, new Color(1f, 0.76f, 0.2f), 16f, true);
            foreach (var x in s.Strikes)
                if (now < x.At + 1f) Dot(x.Pos, new Color(1f, 0.15f, 0.05f, 0.5f + 0.5f * Mathf.Sin(now * 14f)), 26f, true);
            for (int i = used; i < dots.Count; i++) dots[i].enabled = false;
            for (int i = 0; i < marks.Count; i++)
            {
                var (back, letter) = marks[i];
                bool on = i < s.Zones.Count;
                if (back.gameObject.activeSelf != on) back.gameObject.SetActive(on);
                if (!on) continue;
                var z = s.Zones[i];
                var at = Vector2.ClampMagnitude(At(z.Pos), Size * 0.5f - 4f);
                back.rectTransform.At(0.5f, 0.5f, at.x, at.y, 30, 30);
                back.color = s.SideColor(z.Owner);
                letter.text = Rules.ZoneLetter(s.Rule, i);
            }
        }

        /// <summary>The map from above, once for a map and its time of day.</summary>
        private void TakePicture(Session s)
        {
            string of = World.LayoutOf(s.Config.Map) + ":" + s.Config.Map;
            if (of == shotOf) return;
            shotOf = of;
            const int n = 512;
            var w = World.I;
            float half = w.Radius;
            middle = w.Center;
            foreach (var p in w.Waypoints) half = Mathf.Max(half, Mathf.Max(Mathf.Abs(p.x - middle.x), Mathf.Abs(p.z - middle.z)));
            half = Mathf.Min(half + 14f, 220f);
            var go = new GameObject("RadarCamera");
            var rt = RenderTexture.GetTemporary(n, n, 24, RenderTextureFormat.ARGB32);
            var fog = Shader.GetGlobalVector("_UAFogP");
            var before = RenderTexture.active;
            try
            {
                var cam = go.AddComponent<Camera>();
                cam.enabled = false;
                cam.orthographic = true;
                cam.orthographicSize = half;
                cam.aspect = 1f;
                cam.nearClipPlane = 1f;
                cam.farClipPlane = 500f;
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = new Color(0.09f, 0.1f, 0.1f);
                cam.useOcclusionCulling = false;
                cam.allowMSAA = false;
                cam.transform.SetPositionAndRotation(middle + Vector3.up * 220f, Quaternion.Euler(90f, 0f, 0f));
                cam.targetTexture = rt;
                Shader.SetGlobalVector("_UAFogP", Vector4.zero);
                cam.Render();
                RenderTexture.active = rt;
                if (shot == null) shot = new Texture2D(n, n, TextureFormat.RGB24, true) { wrapMode = TextureWrapMode.Clamp, name = "RadarMap" };
                shot.ReadPixels(new Rect(0, 0, n, n), 0, 0);
                shot.Apply(true);
                picture.texture = shot;
                picture.enabled = true;
                picture.rectTransform.sizeDelta = Vector2.one * half * 2f * Px;
            }
            catch (System.Exception e) { Debug.LogWarning("radar picture: " + e.Message); picture.enabled = false; }
            finally
            {
                Shader.SetGlobalVector("_UAFogP", fog);
                RenderTexture.active = before;
                RenderTexture.ReleaseTemporary(rt);
                Object.Destroy(go);
            }
        }
    }
}
