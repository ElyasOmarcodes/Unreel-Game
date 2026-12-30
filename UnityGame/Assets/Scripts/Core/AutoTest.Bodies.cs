using System.Collections;
using System.Linq;
using UnityEngine;

namespace UA
{
    /// <summary>
    /// The players' bodies looked at closely ("-autotest look -maps steelcity,bodies"): every gun at the shoulder from
    /// the side and the front, walking and running, the feet on uneven ground, a hit, and the dead falling.
    /// </summary>
    public partial class AutoTest
    {
        private int bodyShot;

        private IEnumerator Body(string name) => Shot($"bodies-{bodyShot++:00}-{name}");

        private IEnumerator LookAtBodies(int layout)
        {
            var app = App.I;
            var s = Session.I;
            var cam = CameraRig.I;
            Settings.Quality = 2;
            app.ShowScreen("showcase");
            CameraRig.Frozen = true;
            World.I.ApplyLighting(layout * 3);
            yield return Until(() => World.I.MapReady, 60);
            // the guns, one body each, in the air over the map
            var prefab = Resources.Load<GameObject>("Agent");
            string[] looks = { "SWAT", "RIFLEMAN", "RED BERET", "BLACK SQUAD", "UNDERCOVER", "TEAM 1", "MERCENARY", "DESERT SCOUT", "SOLDIER", "ELDER", "OPERATIVE", "BODYGUARD" };
            var at = new Vector3(0f, 300f, 0f);
            for (int page = 0; page < 2; page++)
            {
                var row = new System.Collections.Generic.List<Agent>();
                for (int i = 0; i < 6; i++)
                {
                    int gun = page * 6 + i;
                    if (gun >= Weapons.Count) break;
                    var a = Instantiate(prefab, at + new Vector3(i * 1.35f, 0f, 0f), Quaternion.Euler(0f, 90f, 0f)).GetComponent<Agent>();
                    a.Controller.enabled = false;
                    a.SetTeamColor(i % 2 == 0 ? new Color(0.18f, 0.42f, 0.95f) : new Color(0.95f, 0.25f, 0.2f));
                    a.SetLook(Wardrobe.PresetLook(Wardrobe.PresetIndex(looks[gun % looks.Length])));
                    a.SetWeapon(gun);
                    row.Add(a);
                }
                void Look(float yaw, Vector3 from, Vector3 to, float fov)
                {
                    foreach (var a in row) a.transform.rotation = Quaternion.Euler(0f, yaw, 0f);
                    cam.transform.SetPositionAndRotation(from, Quaternion.LookRotation(to - from));
                    cam.Cam.fieldOfView = fov;
                }
                var mid = at + new Vector3(3.4f, 1.15f, 0f);
                Look(90f, mid + new Vector3(0f, 0.15f, -6.4f), mid, 36f);
                yield return Wait(0.9f);
                yield return Body($"guns-{page + 1}-right-side");
                Look(270f, mid + new Vector3(0f, 0.15f, -6.4f), mid, 36f);
                yield return Wait(0.5f);
                yield return Body($"guns-{page + 1}-left-side");
                Look(205f, mid + new Vector3(0f, 0.15f, -6.4f), mid, 36f);
                yield return Wait(0.5f);
                yield return Body($"guns-{page + 1}-front");
                // two of them close: the hands on the gun, the stock in the shoulder
                for (int i = 0; i < 2 && page == 0; i++)
                {
                    var head = at + new Vector3(i * 1.35f, 1.4f, 0f);
                    Look(270f, head + new Vector3(-0.35f, 0.1f, -1.25f), head + new Vector3(-0.3f, -0.05f, 0f), 42f);
                    yield return Wait(0.4f);
                    yield return Body($"close-{i + 1}");
                }
                foreach (float move in new[] { 0.5f, 1f })
                {
                    if (page == 1) break;
                    foreach (var a in row) a.Anim.SetFloat("MoveY", move);
                    Look(90f, mid + new Vector3(0f, 0.15f, -6.4f), mid, 36f);
                    yield return Wait(0.7f);
                    yield return Body(move < 0.8f ? "walking" : "running");
                }
                foreach (var a in row) Destroy(a.gameObject);
                yield return null;
            }

            // in a match
            CameraRig.Frozen = false;
            yield return StartPractice(Rules.Battle, layout * 3);
            if (s.Phase != Phase.Playing || Mine == null) { App.Log("bodies: the match did not start (Error)"); yield break; }
            CameraRig.Frozen = true;
            Hud.I?.gameObject.SetActive(false);
            var me = Mine;
            void From(Vector3 of, Vector3 way, float far, float high, float fov = 45f)
            {
                var eye = of + way.normalized * far + Vector3.up * high;
                if (Physics.Linecast(of, eye, out var wall, World.EnvMask, QueryTriggerInteraction.Ignore)) eye = Vector3.Lerp(of, wall.point, 0.88f);
                cam.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(of - eye));
                cam.Cam.fieldOfView = fov;
            }
            // where the ground under the two feet is not level (a step, a kerb, a slope)
            int shown = 0;
            foreach (var w in World.I.Waypoints.OrderBy(w => (w - s.Local.Pos).sqrMagnitude))
            {
                if (shown >= 3) break;
                for (int k = 0; k < 8; k++)
                {
                    var p = w + Quaternion.Euler(0f, k * 45f, 0f) * Vector3.forward * 0.8f;
                    if (!Physics.Raycast(p + Vector3.up * 1.2f, Vector3.down, out var g, 2.4f, World.EnvMask, QueryTriggerInteraction.Ignore)) continue;
                    if (!Physics.Raycast(p + new Vector3(0.22f, 1.2f, 0f), Vector3.down, out var h, 2.4f, World.EnvMask, QueryTriggerInteraction.Ignore)) continue;
                    if (Mathf.Abs(g.point.y - h.point.y) < 0.12f || Mathf.Abs(g.point.y - h.point.y) > 0.35f || h.normal.y < 0.7f) continue;
                    var stand = (g.point + h.point) / 2f + Vector3.up * 0.25f;
                    if (Physics.CheckCapsule(stand + Vector3.up * 0.6f, stand + Vector3.up * 1.6f, 0.34f, World.EnvMask, QueryTriggerInteraction.Ignore)) continue;
                    Stand(me, stand, stand + Vector3.forward * 5f);
                    yield return Wait(1f);
                    From(me.transform.position + Vector3.up * 0.55f, new Vector3(0.35f, 0f, 1f), 2.3f, 0.35f, 42f);
                    yield return Wait(0.15f);
                    yield return Body($"feet-{++shown}");
                    break;
                }
            }
            // the film of the first kill first, then a hit and the falls
            KillOne();
            yield return Until(() => !KillCam.Active, 14);
            yield return Wait(0.6f);
            CameraRig.Frozen = true;
            for (int n = 0; n < 4; n++)
            {
                yield return Until(() => s.Local.Alive && s.Players.Values.Any(p => p.IsBot && p.Alive && !MatchConfig.Mates(p, s.Local)), 9);
                var prey = s.Players.Values.FirstOrDefault(p => p.IsBot && p.Alive && !MatchConfig.Mates(p, s.Local));
                if (prey == null || !World.I.Agents.TryGetValue(prey.Id, out var body) || body == null) continue;
                var way = body.transform.right * (n % 2 == 0 ? 1f : -1f) - body.transform.forward * 0.8f;
                var side = Vector3.Cross(Vector3.up, way);
                From(body.transform.position + Vector3.up * 0.9f, side, 3.6f, 0.5f);
                if (n == 0)
                {
                    body.Hurt(body.Chest, way, 1.2f);
                    yield return Wait(0.09f);
                    yield return Body("hit");
                    yield return Wait(0.6f);
                }
                var there = body.transform.position;
                float scale = Time.timeScale;
                From(there + Vector3.up * 0.7f, side, 3.8f, 0.6f);
                if (n < 2) body.Hurt(body.Chest + Vector3.up * 0.1f, way, 1.2f);
                else if (n == 2 && body.Head != null) body.Hurt(body.Head.position, way, 1.5f);
                else Effects.Explosion(there - way.normalized * 1.6f + Vector3.up * 0.2f);
                s.TestKill(s.LocalId, prey.Id);
                prey.RespawnAt = Time.unscaledTime + 600f;            // (it lies there until all the pictures are taken: the match's clock does not slow down)
                float born = Time.time;
                foreach (float t in new[] { 0.18f, 0.42f, 0.8f, 2.4f })
                {
                    if (t > 2f) Time.timeScale = scale; else Time.timeScale = 0.3f;
                    float patience = Time.realtimeSinceStartup + 20f;
                    while (Time.time - born < t && Time.realtimeSinceStartup < patience) yield return null;
                    var now = body != null && body.Head != null ? body.Head.position : there;
                    From(Vector3.Lerp(there, now, 0.6f) + Vector3.up * 0.4f, side, n == 3 ? 4.6f : 3.6f, n == 3 ? 1f : 0.8f);
                    if (t < 2f) Time.timeScale = 0.02f;
                    yield return Body($"fall-{n + 1}-{Mathf.RoundToInt(t * 100):000}");
                }
                Time.timeScale = scale;
                prey.RespawnAt = Time.unscaledTime;
                App.Log($"bodies: fall {n + 1}: head {(body != null && body.Head != null ? body.Head.position.y - there.y : 0f):0.00} m over the ground, {(body != null && body.Head != null ? Vector3.Distance(body.Head.position, there) : 0f):0.00} m from where it stood");
            }
            Hud.I?.gameObject.SetActive(true);
            CameraRig.Frozen = false;
            s.EndMatch();
            yield return Until(() => app.Current == "results", 12);
            app.LeaveGroup();
            yield return Until(() => app.Current == "menu", 6);
        }
    }
}
