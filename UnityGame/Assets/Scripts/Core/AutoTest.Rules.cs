using System;
using System.Collections;
using System.Linq;
using UnityEngine;

namespace UA
{
    /// <summary>
    /// The rules of a match played and photographed ("-autotest look -maps oldtown,rules"): a zone taken, the
    /// weapons of GUN GAME, the closing ring and a round of LAST STAND, the air strike, a wall blown open,
    /// the medals, the radar and the pages of the menu that belong to them.
    /// </summary>
    public partial class AutoTest
    {
        private int ruleShot;

        private IEnumerator Rule(string name) => Shot($"rules-{ruleShot++:00}-{name}");

        private IEnumerator LookAtRules(int layout)
        {
            var app = App.I;
            var s = Session.I;
            CameraRig.Frozen = false;
            Settings.Quality = 2;
            app.ShowScreen("menu");
            yield return Wait(1.2f);
            yield return Rule("menu");
            app.ShowScreen("settings");
            yield return Wait(0.8f);
            yield return Rule("settings");
            for (byte rule = 0; rule < Rules.Count; rule++)
            {
                yield return StartPractice(rule, layout * 3 + (rule == Rules.LastStand ? 1 : 0));
                if (s.Phase != Phase.Playing || s.Local == null) { App.Log($"rules: {Rules.Names[rule]} did not start (Error)"); continue; }
                switch (rule)
                {
                    case Rules.Battle: yield return SeeBattle(); break;
                    case Rules.Domination: yield return SeeZones(); break;
                    case Rules.GunGame: yield return SeeLadder(); break;
                    case Rules.Stronghold: yield return SeeStronghold(); break;
                    default: yield return SeeRing(); break;
                }
                App.Log($"rules: {Rules.Names[rule]} played, {s.Standings().Count} sides, best {(s.Standings().Count > 0 ? s.Standings()[0].score : 0)}");
                Controls.SimMove = Controls.SimLook = Vector2.zero;
                Controls.SimFire = false;
                if (s.Phase == Phase.Playing) s.EndMatch();
                yield return Until(() => app.Current == "results", 12);
                yield return Wait(1.6f);
                yield return Rule("results-" + Rules.Names[rule].ToLowerInvariant().Replace(' ', '-'));
                app.LeaveGroup();
                yield return Until(() => app.Current == "menu", 6);
                yield return Wait(0.8f);
            }
            yield return Rule("menu-after");
        }

        private IEnumerator StartPractice(byte rule, int map)
        {
            var app = App.I;
            var s = Session.I;
            Settings.Team = 1;
            app.OpenCreate(true);
            app.Draft.Mode = Mode.TeamDeathmatch;
            app.Draft.Rule = rule;
            app.Draft.Kind = 0;
            app.Draft.Map = (byte)map;
            app.Draft.Minutes = 5;
            app.Draft.Bots = 7;
            app.Draft.BotSkill = 0;
            app.ShowScreen("menu");
            app.ShowScreen("create");
            yield return Wait(0.8f);
            yield return Rule("create-" + Rules.Names[rule].ToLowerInvariant().Replace(' ', '-'));
            app.CreateFromDraft();
            yield return Until(() => app.Current == "lobby" && World.I != null && World.I.MapReady, 40);
            yield return Wait(0.8f);
            s.StartMatch();
            yield return Until(() => s.Phase == Phase.Playing && World.I.Agents.ContainsKey(s.LocalId), 14);
            Bot.HoldFire = true;
            yield return Wait(1.2f);
        }

        private Agent Mine => World.I.Agents.TryGetValue(Session.I.LocalId, out var a) ? a : null;

        /// <summary>A bot of another side dies by the player's hand; false when there is none alive.</summary>
        private static bool KillOne()
        {
            var s = Session.I;
            var prey = s.Players.Values.FirstOrDefault(p => p.IsBot && p.Alive && !MatchConfig.Mates(p, s.Local));
            if (prey == null || !s.Local.Alive) return false;
            s.TestKill(s.LocalId, prey.Id);
            return true;
        }

        private IEnumerator SeeBattle()
        {
            var s = Session.I;
            yield return Rule("battle-start");
            // a wall that breaks: before, the blast, after
            var wall = Breakable.All.Where(b => b.Kind == Breakable.Wall).OrderBy(b => (b.transform.position - s.Local.Pos).sqrMagnitude).FirstOrDefault();
            App.Log($"rules: {Breakable.All.Count} things that break");
            if (wall != null && Mine != null)
            {
                // from whichever side has room
                Vector3 at = wall.transform.position, best = at;
                float room = -1f;
                foreach (float q in new[] { 1f, -1f })
                {
                    var way = wall.transform.forward * q;
                    float d = Physics.Raycast(at + Vector3.up * 1.2f + way * 0.4f, way, out var hit, 7f, World.EnvMask) ? hit.distance : 7f;
                    if (d > room) { room = d; best = at + way * Mathf.Min(5.5f, d - 0.3f); }
                }
                if (Physics.Raycast(best + Vector3.up * 1.2f, Vector3.down, out var ground, 6f, World.EnvMask)) best = ground.point;
                Stand(Mine, best + Vector3.up * 0.05f, at);
                yield return Wait(1f);
                yield return Rule("wall-whole");
                s.TestBreak(wall, best + Vector3.up);
                yield return Wait(0.18f);
                yield return Rule("wall-breaking");
                yield return Wait(2.6f);
                yield return Rule("wall-broken");
            }
            // kills in a row: medals, the streak's rewards
            for (int i = 0; i < 5; i++)
            {
                yield return Until(() => s.Local.Alive && s.Players.Values.Any(p => p.IsBot && p.Alive && !MatchConfig.Mates(p, s.Local)), 9);
                KillOne();
                yield return Until(() => !KillCam.Active, 12);
                yield return Wait(i == 0 ? 0.8f : 0.4f);
                if (i == 0 || i == 2 || i == 4) yield return Rule($"medal-{i + 1}");
            }
            s.GiveReward(Rules.Scan);
            yield return Wait(0.4f);
            Controls.SimStreak = true;
            yield return Wait(1.6f);
            yield return Rule("radar-scan");
            s.GiveReward(Rules.Strike);
            // out in the open, looking along the longest free way
            var open = World.I.Spawns.OrderByDescending(p => Enumerable.Range(0, 12).Max(k => Free(p, k * 30f))).First();
            float turn = Enumerable.Range(0, 12).Select(k => k * 30f).OrderByDescending(k => Free(open, k)).First();
            Stand(Mine, open + Vector3.up * 0.05f, open + Quaternion.Euler(0f, turn, 0f) * Vector3.forward * 10f);
            CameraRig.I.Pitch = 3f;
            yield return Wait(0.8f);
            Controls.SimStreak = true;
            yield return Wait(1.2f);
            yield return Rule("strike-called");
            var strike = s.Strikes.FirstOrDefault();
            App.Log($"rules: strike {(strike == null ? "missing (Error)" : $"{(strike.Pos - s.Local.Pos).magnitude:0} m away")}");
            if (strike != null)
            {
                CameraRig.I.Pitch = 12f;
                foreach (var (t, name) in new[] { (-0.9f, "jet"), (0.15f, "bombs"), (0.7f, "bombs-2"), (1.6f, "bombs-3"), (3.4f, "bombs-smoke") })
                {
                    yield return Until(() => Time.unscaledTime >= strike.At + t, 8);
                    yield return Rule("strike-" + name);
                }
            }
            Controls.SimScore = true;
            yield return Wait(0.4f);
            yield return Rule("scoreboard");
            Controls.SimScore = false;
        }

        private static float Free(Vector3 from, float yaw)
        {
            var way = Quaternion.Euler(-2f, yaw, 0f) * Vector3.forward;
            float d = Physics.Raycast(from + Vector3.up * 1.5f, way, out var hit, 70f, World.EnvMask) ? hit.distance : 70f;
            return Mathf.Min(d, 45f);
        }

        private IEnumerator SeeZones()
        {
            var s = Session.I;
            yield return Rule("domination-start");
            foreach (var z in s.Zones) App.Log($"rules: zone at {z.Pos}");
            for (int i = 0; i < s.Zones.Count; i++)
            {
                var z = s.Zones[i].Pos;
                float turn = Enumerable.Range(0, 12).Select(k => k * 30f).OrderByDescending(k => Free(z, k)).First();
                var from = z + Quaternion.Euler(0f, turn, 0f) * Vector3.forward * Mathf.Min(12f, Free(z, turn) - 1f);
                if (Physics.Raycast(from + Vector3.up * 3f, Vector3.down, out var ground, 9f, World.EnvMask)) from = ground.point;
                if (Mine == null) yield break;
                Stand(Mine, from + Vector3.up * 0.05f, z);
                CameraRig.I.Pitch = 2f;
                yield return Wait(0.9f);
                yield return Rule($"zone-{Rules.ZoneNames[i % 3]}");
            }
            if (s.Zones.Count > 0 && Mine != null)
            {
                Stand(Mine, s.Zones[0].Pos + new Vector3(2.2f, 0.05f, 0f), s.Zones[0].Pos);
                yield return Wait(3f);
                yield return Rule("zone-taking");
                yield return Until(() => s.Zones[0].Owner == Session.SideOf(s.Local), 12);
                yield return Wait(0.5f);
                yield return Rule("zone-taken");
                App.Log($"rules: zone A belongs to {s.SideName(s.Zones[0].Owner)}");
            }
            // the bots play it by themselves for a while
            Bot.HoldFire = false;
            yield return Wait(22f);
            yield return Rule("domination-later");
            App.Log($"rules: domination after a while: {string.Join(", ", s.Standings().Select(x => s.SideName(x.side) + " " + x.score))}; zones {string.Join(",", s.Zones.Select(z => s.SideName(z.Owner)))}");
        }

        /// <summary>STRONGHOLD: taken, held for points, and gone to its next place.</summary>
        private IEnumerator SeeStronghold()
        {
            var s = Session.I;
            if (s.Zones.Count == 0 || Mine == null) { App.Log("rules: no stronghold (Error)"); yield break; }
            var first = s.Zones[0].Pos;
            Stand(Mine, first + new Vector3(2.2f, 0.05f, 0f), first);
            yield return Until(() => s.Zones[0].Owner == Session.SideOf(s.Local), 14);
            int before = s.ScoreOf(s.Local);
            yield return Wait(4f);
            yield return Rule("stronghold-held");
            App.Log($"rules: stronghold held by {s.SideName(s.Zones[0].Owner)}, {s.ScoreOf(s.Local) - before} points in 4 s");
            s.TestStronghold(58f);
            yield return Until(() => (s.Zones[0].Pos - first).sqrMagnitude > 1f, 70);
            yield return Wait(1f);
            yield return Rule("stronghold-moved");
            App.Log($"rules: the stronghold is at {s.Zones[0].Pos}, {(s.Zones[0].Pos - first).magnitude:0} m from the first place, held by '{s.SideName(s.Zones[0].Owner)}'");
            // the bots play it by themselves for a while
            Bot.HoldFire = false;
            yield return Wait(24f);
            yield return Rule("stronghold-later");
            App.Log($"rules: stronghold after a while: {string.Join(", ", s.Standings().Select(x => s.SideName(x.side) + " " + x.score))}; {s.Players.Values.Count(p => p.Alive && (p.Pos - s.Zones[0].Pos).magnitude < 15f)} players near it");
        }

        private IEnumerator SeeLadder()
        {
            var s = Session.I;
            yield return Rule("gun-game-start");
            for (int i = 0; i < 3; i++)
            {
                yield return Until(() => s.Local.Alive && s.Players.Values.Any(p => p.IsBot && p.Alive && !MatchConfig.Mates(p, s.Local)), 9);
                KillOne();
                yield return Until(() => !KillCam.Active, 12);
                yield return Wait(0.8f);
                yield return Rule($"gun-game-{i + 2}");
                App.Log($"rules: ladder weapon {Weapons.Get(s.Local.Weapon).Name}");
            }
        }

        private IEnumerator SeeRing()
        {
            var s = Session.I;
            yield return Rule("last-stand-start");
            s.TestRing(20f);                         // the first closing at once
            yield return Until(() => Time.unscaledTime > s.Ring.ShrinkAt + 6f, 30);
            if (Mine == null) yield break;
            // at its edge, looking along it
            var c = s.Ring.Center(Time.unscaledTime);
            float r = s.Ring.Radius(Time.unscaledTime);
            var edge = World.I.Waypoints.OrderBy(p => Mathf.Abs(new Vector2(p.x - c.x, p.z - c.z).magnitude - r + 9f)).First();
            var out2 = edge - c;
            out2.y = 0f;
            Stand(Mine, edge + Vector3.up * 0.05f, edge + Quaternion.Euler(0f, 35f, 0f) * out2.normalized * 10f);
            CameraRig.I.Pitch = 2f;
            yield return Wait(0.7f);
            yield return Rule("ring");
            var beyond = World.I.Waypoints.OrderBy(p => Mathf.Abs(s.Ring.Outside(p, Time.unscaledTime) - 7f)).First();
            Stand(Mine, beyond + Vector3.up * 0.05f, c);
            yield return Wait(1.3f);
            yield return Rule("ring-outside");
            Stand(Mine, s.Ring.To + Vector3.up * 0.05f, s.Ring.To + Vector3.forward);
            // the others fall: the round is won, and the next one begins
            for (int i = 0; i < 9 && !s.BetweenRounds; i++)
            {
                if (!KillOne()) { yield return Wait(0.5f); if (!KillOne()) break; }
                yield return Until(() => !KillCam.Active, 12);
                yield return Wait(0.15f);
            }
            yield return Until(() => s.BetweenRounds, 4);
            yield return Wait(0.8f);
            yield return Rule("round-won");
            App.Log($"rules: round {s.Round}, between {s.BetweenRounds}, winner {s.SideName(s.RoundWinner)}");
            yield return Until(() => !s.BetweenRounds, 10);
            yield return Wait(1.2f);
            yield return Rule("round-2");
            // down in the second round: one looks on through a mate's eyes
            var enemy = s.Players.Values.FirstOrDefault(p => p.IsBot && p.Alive && !MatchConfig.Mates(p, s.Local));
            if (enemy != null) s.TestKill(enemy.Id, s.LocalId);
            yield return Wait(1f);
            yield return Rule("down");
            yield return Wait(3f);
            yield return Rule("watching");
        }
    }
}
