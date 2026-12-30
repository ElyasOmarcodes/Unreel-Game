using System;
using System.Collections;
using System.Linq;
using UnityEngine;

namespace UA
{
    /// <summary>
    /// A quick look at some maps ("-autotest look -maps village,oldtown"): the desktop build photographs the places
    /// the map names itself (MapLayout.Views; for the older maps those of the tour), and writes down what each
    /// picture costs (renderers and triangles in view), to be seen before a whole build is made.
    /// </summary>
    public partial class AutoTest
    {
        private static readonly string[] LookNames = { "steelcity", "zahra", "village", "oldtown", "hill" };

        private IEnumerator LookAtMaps()
        {
            var app = App.I;
            var cam = CameraRig.I;
            var args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-maps");
            var wanted = (at >= 0 && at + 1 < args.Length ? args[at + 1] : "all").Split(',');
            yield return Wait(1.5f);
            CameraRig.Frozen = true;
            Settings.LanguagePicked = Settings.Welcomed = true;
            app.ShowScreen("showcase");
            Settings.Quality = 2;
            for (int layout = 0; layout < World.I.Layouts.Length && layout < LookNames.Length; layout++)
            {
                if (!wanted.Contains(LookNames[layout]) && !wanted.Contains("all")) continue;
                var map = World.I.Layouts[layout];
                var views = map.Views != null && map.Views.Length > 0 ? map.Views
                    : TourViews.Where(v => v.map / 3 == layout).Select(v => new MapView(v.name, v.map % 3, v.from, v.to)).ToArray();
                int n = 0;
                foreach (var v in views.OrderBy(v => v.Preset))
                {
                    World.I.ApplyLighting(layout * 3 + v.Preset);
                    yield return Until(() => World.I.MapReady, 60);
                    cam.transform.SetPositionAndRotation(v.From, Quaternion.LookRotation(v.To - v.From));
                    cam.Cam.fieldOfView = 60f;
                    yield return Wait(n == 0 ? 1.5f : 0.35f);
                    yield return Shot($"look-{LookNames[layout]}-{n++:00}-{v.Name}");
                    Cost(cam.Cam, v.Name);
                    Missing(cam.Cam, v.Name);
                }
                yield return LookAtBlast(layout, views, cam);
                // from straight above, the whole map
                World.I.ApplyLighting(layout * 3);
                var c = map.Center;
                float r = map.Radius;
                float far = cam.Cam.farClipPlane;
                cam.Cam.orthographic = true;
                cam.Cam.orthographicSize = r * 1.02f;
                cam.Cam.farClipPlane = 600f;
                cam.transform.SetPositionAndRotation(c + Vector3.up * 250f, Quaternion.LookRotation(Vector3.down, Vector3.forward));
                yield return Wait(0.6f);
                yield return Shot($"look-{LookNames[layout]}-99-above");
                cam.Cam.orthographic = false;
                cam.Cam.farClipPlane = far;
                // the same place on a weak phone's settings
                if (views.Length > 0)
                {
                    Settings.Quality = 0;
                    var v = views[0];
                    cam.transform.SetPositionAndRotation(v.From, Quaternion.LookRotation(v.To - v.From));
                    yield return Wait(0.8f);
                    yield return Shot($"look-{LookNames[layout]}-98-low-graphics");
                    Settings.Quality = 2;
                }
            }
            if (wanted.Contains("bodies"))
            {
                int first = Array.FindIndex(LookNames, n => wanted.Contains(n) || wanted.Contains("all"));
                yield return LookAtBodies(Mathf.Max(0, first));
            }
            if (wanted.Contains("rules"))
            {
                int first = Array.FindIndex(LookNames, n => wanted.Contains(n) || wanted.Contains("all"));
                yield return LookAtRules(Mathf.Max(0, first));
            }
        }

        /// <summary>An explosion as it goes on, by day and by night: photographed in slow motion.</summary>
        private IEnumerator LookAtBlast(int layout, MapView[] views, CameraRig cam)
        {
            string[] places = { "square", "court", "bazaar", "street" };
            if (views.Length == 0) yield break;
            var v = views.OrderBy(x => places.Any(p => x.Name.Contains(p)) ? 0 : 1).First();
            foreach (int preset in new[] { 0, 2 })
            {
                World.I.ApplyLighting(layout * 3 + preset);
                cam.transform.SetPositionAndRotation(v.From, Quaternion.LookRotation(v.To - v.From));
                yield return Wait(0.6f);
                var way = v.To - v.From;
                way.y = 0f;
                var at = v.From + way.normalized * 11f;
                if (Physics.Raycast(at + Vector3.up * 2f, Vector3.down, out var ground, 12f, World.EnvMask, QueryTriggerInteraction.Ignore)) at = ground.point;
                cam.transform.rotation = Quaternion.LookRotation(at + Vector3.up * 2f - v.From);
                float scale = Time.timeScale;
                Time.timeScale = 0.05f;
                Effects.BigExplosion(at + Vector3.up * 0.3f, preset == 0 ? 3 : 2);
                float born = Time.time;
                int n = 0;
                foreach (float t in preset == 0 ? new[] { 0.04f, 0.14f, 0.32f, 0.65f, 1.2f, 2.2f } : new[] { 0.14f, 0.9f })
                {
                    Time.timeScale = 0.25f;
                    float patience = Time.realtimeSinceStartup + 25f;
                    while (Time.time - born < t && Time.realtimeSinceStartup < patience) yield return null;
                    Time.timeScale = 0.01f;
                    yield return Shot($"look-{LookNames[layout]}-9{(preset == 0 ? 0 : 6) + n}-blast-{(preset == 0 ? "day" : "night")}-{Mathf.RoundToInt(t * 100):000}");
                    n++;
                }
                Time.timeScale = scale;
                yield return Wait(0.3f);
            }
        }

        /// <summary>
        /// Nothing may be missing from afar and stand there when one walks up: from a view, with each graphics setting, what
        /// is not drawn because of its distance though it would take up more than a few points of the picture (720 lines).
        /// </summary>
        private static void Missing(Camera cam, string name)
        {
            var planes = GeometryUtility.CalculateFrustumPlanes(cam);
            var eye = cam.transform.position;
            float tan = Mathf.Tan(cam.fieldOfView * 0.5f * Mathf.Deg2Rad);
            int was = Settings.Quality;
            for (int q = 0; q < 3; q++)
            {
                Settings.Quality = q;
                int lost = 0;
                float worst = 0f;
                string what = "";
                foreach (var g in FindObjectsByType<LODGroup>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
                {
                    var lods = g.GetLODs();
                    var r = lods[lods.Length - 1].renderers.FirstOrDefault(x => x != null);
                    if (r == null || !GeometryUtility.TestPlanesAABB(planes, r.bounds)) continue;
                    if (r.sharedMaterial != null && r.sharedMaterial.HasProperty("_Thins") && r.sharedMaterial.GetFloat("_Thins") > 0f) continue;   // grass
                    var scale = g.transform.lossyScale;
                    float size = g.size * Mathf.Max(Mathf.Abs(scale.x), Mathf.Abs(scale.y), Mathf.Abs(scale.z));
                    float share = size / (2f * Mathf.Max(0.1f, Vector3.Distance(eye, g.transform.TransformPoint(g.localReferencePoint))) * tan);
                    if (share * QualitySettings.lodBias >= lods[lods.Length - 1].screenRelativeTransitionHeight || share * 720f < 8f) continue;
                    lost++;
                    if (share > worst) { worst = share; what = g.name; }
                }
                foreach (var r in FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
                {
                    int layer = r.gameObject.layer;
                    float end = cam.layerCullDistances[layer];
                    if (!r.enabled || end <= 0f || layer == Settings.DetailLayer || layer == Settings.SmallLayer) continue;   // (their pieces are small by rule)
                    float d = Mathf.Sqrt(r.bounds.SqrDistance(eye));
                    if (d < end || !GeometryUtility.TestPlanesAABB(planes, r.bounds)) continue;
                    lost++;
                    float share = r.bounds.size.magnitude / (2f * d * tan);
                    if (share > worst) { worst = share; what = r.name; }
                }
                if (lost > 0) App.Log($"view {name}: MISSING with graphics {q}: {lost} things, the biggest {what}, {worst * 720f:F0} points high");
            }
            Settings.Quality = was;
        }

        /// <summary>What a view costs: the renderers and triangles inside the camera's picture.</summary>
        private static void Cost(Camera cam, string name)
        {
            var planes = GeometryUtility.CalculateFrustumPlanes(cam);
            long triangles = 0;
            int renderers = 0;
            foreach (var r in FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                if (!r.enabled || !r.isVisible || !GeometryUtility.TestPlanesAABB(planes, r.bounds)) continue;   // (a level of detail not in use is not visible)
                var f = r.GetComponent<MeshFilter>();
                if (f == null || f.sharedMesh == null) continue;
                renderers++;
                for (int s = 0; s < f.sharedMesh.subMeshCount; s++) triangles += f.sharedMesh.GetIndexCount(s) / 3;
            }
            App.Log($"view {name}: {renderers} renderers, {triangles / 1000} thousand triangles");
        }
    }
}
