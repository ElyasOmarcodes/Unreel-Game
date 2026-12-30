using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace UA
{
    /// <summary>
    /// The light of a map at a time of day: a photographed sky (Resources/Sky, made by Tools/skies), the sun
    /// standing where it stands in the picture, the light of that very sky from every side (ambient light and
    /// reflections made from the picture), the fog, and the film: exposure, contrast and the tint of the dark and
    /// the bright tones. Everything the shaders need goes out as global values (Shaders/UACore.cginc).
    /// </summary>
    public static class Skies
    {
        /// <summary>The sky's light against the sun's: more than in nature, as a cameraman fills the shade.</summary>
        private const float Fill = 1.45f;

        /// <summary>The picture is through the film curve at this exposure already (Tools/skies/skies.py).</summary>
        public const float PictureExposure = 0.72f;

        public class Look
        {
            public string Sky = "Clear";
            /// <summary>Where the sun stands: degrees round from north (+z over +x) and above the horizon.</summary>
            public float Azimuth = 145f, Height = 43f;
            /// <summary>Its light: colour (linear) and strength; a white wall it falls on straight gives back that much.</summary>
            public Color Sun = new Color(1f, 0.94f, 0.84f);
            public float Power = 2.7f;
            /// <summary>How much of the sky's light there is (1: as in the picture), and its tint.</summary>
            public float Ambient = 1f;
            public Color AmbientTint = Color.white;
            /// <summary>Light that comes evenly from everywhere, besides the sky's own.</summary>
            public Color Even = Color.black;
            /// <summary>1: the colours as the textures have them, bright and clear, 0: through the film curve.</summary>
            public float Plain;
            /// <summary>The colour of the ground and the walls as a whole: what the sunlit ones throw back.</summary>
            public Color Ground = new Color(0.42f, 0.36f, 0.28f);
            public Color Fog = new Color(0.62f, 0.68f, 0.76f), FogSun = new Color(1.1f, 0.95f, 0.75f);
            public float FogDensity = 0.0022f, FogTop = 30f, FogBase = 0f, FogGlow = 7f;
            public float Exposure = 0.50f, Contrast = 1.04f, Saturation = 1.04f;
            public Color Dark = new Color(0.97f, 0.99f, 1.04f), Bright = new Color(1.02f, 1f, 0.97f);
            public float SkyBright = 1f, Haze = 0.75f, HazeUp = 0.10f;
            public float ShadowStrength = 1f;
            /// <summary>Sky light left in the darkest corner.</summary>
            public float Darkest = 0.20f;
            /// <summary>Wind: direction (degrees), strength, flutter.</summary>
            public float WindFrom = 40f, Wind = 1f, Flutter = 0.6f;
        }

        [System.Serializable] private class SkyInfo { public float azimuth, elevation, level; public float[] horizon, light; }

        private static Dictionary<string, SkyInfo> infos;
        private static Material material;
        private static Cubemap mirror;
        private static string shown;

        private static SkyInfo Info(string name)
        {
            if (infos == null)
            {
                infos = new Dictionary<string, SkyInfo>();
                var file = Resources.Load<TextAsset>("Sky/skies");
                // { "Name": {...}, "Name": {...} }: each object read by JsonUtility on its own
                if (file != null)
                    foreach (System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(file.text, "\"(\\w+)\"\\s*:\\s*(\\{[^{}]*\\})"))
                        infos[m.Groups[1].Value] = JsonUtility.FromJson<SkyInfo>(m.Groups[2].Value);
            }
            return infos.TryGetValue(name, out var i) ? i : null;
        }

        /// <summary>The direction towards the sun of a look.</summary>
        public static Vector3 SunDirection(Look look) => Quaternion.Euler(-look.Height, look.Azimuth, 0f) * Vector3.forward;

        /// <summary>The light of the look that is on: the sun's, the sky's on a level surface (linear), the exposure, the colour of the earth here.</summary>
        public static Color SunLight = new Color(2.7f, 2.5f, 2.2f), SkyLight = new Color(0.6f, 0.7f, 0.9f), Earth = new Color(0.45f, 0.38f, 0.29f);
        public static Vector3 ToSun = Vector3.up;
        public static float Exposure = 0.5f;

        public static void Apply(Look look, Light sun, Material skybox, int preset)
        {
            SunLight = look.Sun * look.Power;
            Earth = look.Ground;
            ToSun = SunDirection(look);
            Exposure = look.Exposure;
            var info = Info(look.Sky);
            var toSun = SunDirection(look);
            if (sun != null)
            {
                sun.transform.rotation = Quaternion.LookRotation(-toSun);
                // (Unity takes colour times intensity as a screen value and brightens it by the power 2.2 itself: the
                // looks give the light as it is, so it is handed over turned back)
                var light = look.Sun * look.Power;
                float r = Mathf.Pow(light.r, 1f / 2.2f), g = Mathf.Pow(light.g, 1f / 2.2f), b = Mathf.Pow(light.b, 1f / 2.2f), top = Mathf.Max(r, g, b);
                if (GraphicsSettings.lightsUseLinearIntensity) { sun.color = look.Sun.gamma; sun.intensity = look.Power; }
                else { sun.color = new Color(r / top, g / top, b / top); sun.intensity = top; }
                sun.shadowStrength = look.ShadowStrength;
            }
            RenderSettings.sun = sun;
            RenderSettings.fog = false;   // the fog is in the materials (UACore)

            // the sky, turned so that its sun is where the map's sun is
            if (material == null && skybox != null) material = new Material(skybox) { name = "Sky" };
            float yaw = look.Azimuth - (info != null ? info.azimuth : 0f);
            if (material != null && shown != look.Sky)
            {
                var old = material.GetTexture("_Sky");
                material.SetTexture("_Sky", Resources.Load<Texture2D>("Sky/" + look.Sky));
                if (shown != null && old != null && old != material.GetTexture("_Sky")) Resources.UnloadAsset(old);
                shown = look.Sky;
            }
            if (material != null)
            {
                material.SetFloat("_Yaw", yaw);
                material.SetFloat("_Bright", look.SkyBright);
                material.SetFloat("_Haze", look.Haze);
                material.SetFloat("_HazeUp", look.HazeUp);
                RenderSettings.skybox = material;
            }

            // the light of the sky from every side, and of the ground from below
            var ambient = look.AmbientTint * (look.Ambient * Fill);
            float level = info != null ? info.level : 0.4f;
            var below = new Color(look.Ground.r, look.Ground.g, look.Ground.b) * (level * 0.55f);
            Color Radiance(Vector3 d)
            {
                if (d.y < 0f || info == null || info.light == null || info.light.Length < 32 * 16 * 3) return below * ambient;
                float u = Mathf.Atan2(d.x, d.z) / (2f * Mathf.PI) + 0.5f - yaw / 360f;
                float v = 1f - Mathf.Asin(Mathf.Clamp01(d.y)) / (Mathf.PI / 2f);   // 0 zenith, 1 horizon (rows from the top)
                float x = Mathf.Repeat(u, 1f) * 32f - 0.5f, y = Mathf.Clamp(v * 16f - 0.5f, 0f, 15f);
                int x0 = Mathf.FloorToInt(x), y0 = Mathf.FloorToInt(y);
                float fx = x - x0, fy = y - y0;
                Color At(int i, int j) { int k = (Mathf.Min(j, 15) * 32 + (i % 32 + 32) % 32) * 3; return new Color(info.light[k], info.light[k + 1], info.light[k + 2]); }
                var c = Color.Lerp(Color.Lerp(At(x0, y0), At(x0 + 1, y0), fx), Color.Lerp(At(x0, y0 + 1), At(x0 + 1, y0 + 1), fx), fy);
                return c * ambient;
            }
            var probe = new SphericalHarmonicsL2();
            const int n = 512;
            for (int i = 0; i < n; i++)
            {
                // evenly spread directions; each stands for 4 pi / n of the sphere
                float y = 1f - (i + 0.5f) * 2f / n, r = Mathf.Sqrt(1f - y * y), a = i * 2.39996323f;
                var d = new Vector3(Mathf.Cos(a) * r, y, Mathf.Sin(a) * r);
                var c = Radiance(d);
                c.a = 1f;
                probe.AddDirectionalLight(d, c, 4f / n);   // radiance x solid angle / pi
            }
            probe.AddAmbientLight(look.Even);
            RenderSettings.ambientMode = AmbientMode.Custom;
            RenderSettings.ambientProbe = probe;
            RenderSettings.ambientLight = Radiance(new Vector3(0.3f, 0.9f, 0.3f).normalized) + look.Even;   // for the old materials
            SkyLight = RenderSettings.ambientLight;
            RenderSettings.ambientSkyColor = RenderSettings.ambientLight;
            RenderSettings.ambientEquatorColor = RenderSettings.ambientLight * 0.8f;

            // reflections: the same sky as a small cube
            const int side = 32;
            if (mirror == null) mirror = new Cubemap(side, TextureFormat.RGBAHalf, true) { name = "SkyMirror", filterMode = FilterMode.Trilinear };
            var px = new Color[side * side];
            for (int f = 0; f < 6; f++)
            {
                for (int j = 0; j < side; j++)
                    for (int i = 0; i < side; i++)
                    {
                        float s = (i + 0.5f) / side * 2f - 1f, t = (j + 0.5f) / side * 2f - 1f;
                        Vector3 d = f == 0 ? new Vector3(1, -t, -s) : f == 1 ? new Vector3(-1, -t, s) : f == 2 ? new Vector3(s, 1, t)
                            : f == 3 ? new Vector3(s, -1, -t) : f == 4 ? new Vector3(s, -t, 1) : new Vector3(-s, -t, -1);
                        d.Normalize();
                        var c = Radiance(d);
                        // a soft disc for the sun, so polished metal has something to catch
                        c += look.Sun * (look.Power * 1.5f * Mathf.Pow(Mathf.Clamp01(Vector3.Dot(d, toSun)), 90f));
                        c.a = 1f;
                        px[j * side + i] = c;
                    }
                mirror.SetPixels(px, (CubemapFace)f);
            }
            mirror.Apply(true, false);
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
            RenderSettings.customReflectionTexture = mirror;
            RenderSettings.reflectionIntensity = 1f;

            // the shaders' globals
            float lit = Mathf.Max(0.15f, toSun.y);
            var back = look.Sun * look.Power * lit;
            Shader.SetGlobalVector("_UABounce", new Vector4(back.r * look.Ground.r, back.g * look.Ground.g, back.b * look.Ground.b, 0f) * 0.30f);
            Shader.SetGlobalVector("_UALightPick", preset == 0 ? new Vector4(0, 1, 0, 0) : preset == 1 ? new Vector4(0, 0, 1, 0) : new Vector4(0, 0, 0, 1));
            Shader.SetGlobalVector("_UAGrade", new Vector4(look.Exposure, look.Contrast, look.Saturation, look.Plain));
            Shader.SetGlobalVector("_UAShadowTint", look.Dark);
            Shader.SetGlobalVector("_UALightTint", look.Bright);
            Shader.SetGlobalVector("_UAFogColor", look.Fog);
            Shader.SetGlobalVector("_UAFogSun", look.FogSun);
            Shader.SetGlobalVector("_UAFogP", new Vector4(look.FogDensity, 1f / Mathf.Max(1f, look.FogTop), look.FogBase, look.FogGlow));
            Shader.SetGlobalVector("_UASunDir", toSun);
            var wind = Quaternion.Euler(0, look.WindFrom, 0) * Vector3.forward;
            Shader.SetGlobalVector("_UAWind", new Vector4(wind.x, wind.z, look.Wind, look.Flutter));
            darkest = look.Darkest;
            SetVolume(volume, volumeMin, volumeSize);
        }

        private static Texture3D volume;
        private static Vector3 volumeMin, volumeSize = Vector3.one;
        private static float darkest = 0.1f;
        private static Texture3D open;

        /// <summary>The light volume of the map on the screen (null: none, everything sees the whole sky).</summary>
        public static void SetVolume(Texture3D texture, Vector3 min, Vector3 size)
        {
            volume = texture;
            volumeMin = min;
            volumeSize = size;
            if (texture == null)
            {
                if (open == null)
                {
                    open = new Texture3D(2, 2, 2, TextureFormat.RGBA32, false) { name = "OpenSky", wrapMode = TextureWrapMode.Clamp };
                    var white = new Color32[8];
                    for (int i = 0; i < 8; i++) white[i] = new Color32(255, 255, 255, 255);
                    open.SetPixels32(white);
                    open.Apply(false);
                }
                texture = open;
            }
            Shader.SetGlobalTexture("_UALight", texture);
            Shader.SetGlobalVector("_UALightMin", min);
            Shader.SetGlobalVector("_UALightInv", new Vector4(1f / Mathf.Max(0.01f, size.x), 1f / Mathf.Max(0.01f, size.y), 1f / Mathf.Max(0.01f, size.z), 0f));
            float reach = QualitySettings.shadows == ShadowQuality.Disable ? 0f : QualitySettings.shadowDistance;
            // with real shadows the baked ones take over along the last quarter of their reach
            Shader.SetGlobalVector("_UALightP", new Vector4(volume != null ? 1f : 0f, reach * 0.72f, reach > 0f ? 1f / (reach * 0.25f) : 1000f, darkest));
        }

        /// <summary>After the shadow distance changed (graphics settings).</summary>
        public static void Refresh() => SetVolume(volume, volumeMin, volumeSize);

        // ---------------------------------------------------------------- the maps' looks

        private static Look Sunset(float azimuth) => new Look
        {
            Sky = "Golden", Azimuth = azimuth, Height = 15f, Sun = new Color(1f, 0.60f, 0.31f), Power = 3.0f, Ambient = 1.05f,
            Ground = new Color(0.40f, 0.31f, 0.23f), Fog = new Color(0.40f, 0.36f, 0.36f), FogSun = new Color(1.35f, 0.72f, 0.34f), FogDensity = 0.0036f, FogGlow = 5f,
            Exposure = 0.72f, Contrast = 1.06f, Saturation = 1.06f, Dark = new Color(0.94f, 0.97f, 1.08f), Bright = new Color(1.05f, 1f, 0.92f), Haze = 0.6f, HazeUp = 0.09f, Darkest = 0.22f,
        };

        private static Look Night(float azimuth) => new Look
        {
            // moonlight: cool, a little lavender, strong enough to play in
            Sky = "Moon", Azimuth = azimuth, Height = 47f, Sun = new Color(0.62f, 0.70f, 1f), Power = 0.17f, Ambient = 1.7f, AmbientTint = new Color(0.86f, 0.88f, 1.25f),
            Ground = new Color(0.30f, 0.30f, 0.34f), Fog = new Color(0.045f, 0.055f, 0.095f), FogSun = new Color(0.10f, 0.12f, 0.19f), FogDensity = 0.0034f, FogGlow = 6f,
            Exposure = 1.5f, Contrast = 1.03f, Saturation = 0.95f, Dark = new Color(0.95f, 0.96f, 1.12f), Bright = new Color(1f, 1f, 1.02f), SkyBright = 1.15f, Haze = 0.85f, HazeUp = 0.12f, Darkest = 0.30f, Wind = 0.7f,
        };

        /// <summary>The look of a layout (World.Layouts) by day (0), at sunset (1) and at night (2).</summary>
        public static Look For(int layout, int preset)
        {
            // where the sun of each map stands by day; in the evening and at night it has gone round
            float day = layout == World.CityLordLayout ? 150f : layout == World.ZahraLayout ? 214f : layout == World.HillVillageLayout ? 205f : layout == 2 ? 138f : 215f;
            if (preset == 1) return Sunset(day + 75f);
            if (preset == 2) return Night(day - 40f);
            switch (layout)
            {
                case World.CityLordLayout:
                    // Steel City as it always was: its own scene's sun and even sky light, the textures' own colours; the
                    // light of the open sky and the shade under roofs and in corners give the walls their form
                    return new Look
                    {
                        Sky = "Cumulus", Azimuth = day, Height = 50f, Sun = new Color(1f, 0.907f, 0.68f), Power = 1.49f, Ambient = 0.55f, Even = new Color(0.27f, 0.36f, 0.56f), Plain = 1f,
                        Ground = new Color(0.22f, 0.21f, 0.20f), Fog = new Color(0.60f, 0.72f, 0.88f), FogSun = new Color(0.86f, 0.86f, 0.82f), FogDensity = 0.0011f, Exposure = 1f, Contrast = 1f,
                        Saturation = 1.02f, Dark = Color.white, Bright = Color.white, Haze = 0.45f, HazeUp = 0.07f, Darkest = 0.42f,
                    };
                case World.ZahraLayout:      // Al-Zahra: a washed, clear morning of an Andalusian spring, white walls, blue shade, green hills
                    return new Look
                    {
                        Sky = "Cumulus", Azimuth = day, Height = 48f, Sun = new Color(1f, 0.945f, 0.84f), Power = 2.6f, Ambient = 1.12f, Ground = new Color(0.42f, 0.41f, 0.31f), Fog = new Color(0.60f, 0.70f, 0.82f),
                        FogSun = new Color(1f, 0.93f, 0.78f), FogDensity = 0.0013f, Exposure = 0.47f, Contrast = 1.05f, Saturation = 1.10f, Haze = 0.45f, HazeUp = 0.07f, Darkest = 0.30f,
                    };
                case World.HillVillageLayout: // an Aegean summer morning: a clean sun, bright whitewash, blue shade
                    return new Look
                    {
                        Sky = "Cumulus", Azimuth = day, Height = 46f, Sun = new Color(1f, 0.94f, 0.83f), Power = 2.65f, Ambient = 1.08f, Ground = new Color(0.42f, 0.38f, 0.29f), Fog = new Color(0.58f, 0.70f, 0.84f),
                        FogSun = new Color(1.02f, 0.94f, 0.78f), FogDensity = 0.0012f, Exposure = 0.46f, Contrast = 1.06f, Saturation = 1.10f, Haze = 0.45f, HazeUp = 0.07f, Darkest = 0.30f,
                    };
                case 2:                       // the Afghan village: dry, dusty high-country light, warm haze in the valley
                    return new Look
                    {
                        Sky = "Clear", Azimuth = day, Height = 41f, Sun = new Color(1f, 0.90f, 0.74f), Power = 2.8f, Ground = new Color(0.50f, 0.41f, 0.30f), Fog = new Color(0.70f, 0.68f, 0.64f),
                        FogSun = new Color(1.15f, 0.98f, 0.72f), FogDensity = 0.0030f, FogTop = 26f, Exposure = 0.45f, Contrast = 1.06f, Saturation = 1.02f, Dark = new Color(0.98f, 0.99f, 1.03f), Bright = new Color(1.03f, 1f, 0.95f),
                    };
                default:                      // the old city: Steel City's own way (its sun, its even sky light, the textures' own colours), the sun a little lower and warmer
                    return new Look
                    {
                        Sky = "Cumulus", Azimuth = day, Height = 47f, Sun = new Color(1f, 0.905f, 0.70f), Power = 1.52f, Ambient = 0.58f, Even = new Color(0.27f, 0.35f, 0.52f), Plain = 1f,
                        Ground = new Color(0.23f, 0.22f, 0.20f), Fog = new Color(0.60f, 0.71f, 0.86f), FogSun = new Color(0.88f, 0.86f, 0.80f), FogDensity = 0.0011f, Exposure = 1f, Contrast = 1f,
                        Saturation = 1.04f, Dark = Color.white, Bright = Color.white, Haze = 0.45f, HazeUp = 0.07f, Darkest = 0.42f,
                    };
            }
        }
    }
}
