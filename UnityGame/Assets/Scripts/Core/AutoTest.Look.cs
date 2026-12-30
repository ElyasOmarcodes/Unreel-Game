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
                }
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
