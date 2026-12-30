using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace UA
{
    /// <summary>
    /// The player's career, kept on the phone: experience for kills, medals, zones, rounds and matches, the
    /// level and the rank it gives, and three missions a day. Medals are worked out here on every device from
    /// the kills it is told of (the host does not need to know of them).
    /// </summary>
    public static class Career
    {
        public static readonly (int level, string name)[] Ranks =
        {
            (1, "RECRUIT"), (3, "SOLDIER"), (6, "CORPORAL"), (10, "SERGEANT"), (15, "LIEUTENANT"), (21, "CAPTAIN"),
            (28, "MAJOR"), (36, "COLONEL"), (45, "GENERAL"), (55, "LEGEND"),
        };

        public static int Xp => PlayerPrefs.GetInt("xp", 0);
        /// <summary>From one level to the next: 500, 650, 800 ...</summary>
        public static int Need(int level) => 500 + 150 * (level - 1);

        public static int LevelOf(int xp, out int into)
        {
            int level = 1;
            into = xp;
            while (into >= Need(level) && level < 200) into -= Need(level++);
            return level;
        }

        public static string RankName(int level)
        {
            string name = Ranks[0].name;
            foreach (var r in Ranks) if (level >= r.level) name = r.name;
            return name;
        }

        /// <summary>The star count shown beside the rank: where in it the player stands (1 .. 3).</summary>
        public static int Stars(int level)
        {
            for (int i = Ranks.Length - 1; i >= 0; i--)
                if (level >= Ranks[i].level)
                {
                    int next = i + 1 < Ranks.Length ? Ranks[i + 1].level : Ranks[i].level + 12;
                    return 1 + Mathf.Clamp((level - Ranks[i].level) * 3 / Mathf.Max(1, next - Ranks[i].level), 0, 2);
                }
            return 1;
        }

        // ---------------------------------------------------------------- numbers kept for the missions

        public static int Stat(string key) => PlayerPrefs.GetInt("st_" + key, 0);

        private static void Count(string key, int n = 1)
        {
            PlayerPrefs.SetInt("st_" + key, Stat(key) + n);
            CheckMissions();
        }

        public class Mission { public string Stat, Text; public int Goal, Reward, Done; public bool Paid; }

        private static readonly (string stat, string text, int goal, int reward)[] MissionList =
        {
            ("kills", "ELIMINATE {0} ENEMIES", 25, 400), ("heads", "{0} HEADSHOTS", 10, 400), ("matches", "PLAY {0} MATCHES", 3, 300),
            ("wins", "WIN {0} MATCHES", 2, 500), ("zones", "TAKE {0} ZONES", 6, 400), ("rounds", "WIN {0} ROUNDS", 4, 400),
            ("long", "{0} KILLS FROM FAR AWAY", 5, 400), ("blasts", "{0} KILLS WITH EXPLOSIVES", 5, 400), ("streaks", "{0} STREAKS OF FIVE KILLS", 2, 500),
            ("multi", "{0} DOUBLE KILLS", 5, 400), ("ladder", "CLIMB {0} STEPS IN GUN GAME", 12, 400), ("strikes", "CALL {0} AIR STRIKES", 2, 400),
        };

        /// <summary>The three missions of today, the same all day; new ones tomorrow.</summary>
        public static List<Mission> Missions()
        {
            var now = System.DateTime.Now;
            int day = now.Year * 1000 + now.DayOfYear;
            if (PlayerPrefs.GetInt("m_day", 0) != day)
            {
                PlayerPrefs.SetInt("m_day", day);
                var rng = new System.Random(day);
                var pick = Enumerable.Range(0, MissionList.Length).OrderBy(_ => rng.Next()).Take(3).ToArray();
                for (int i = 0; i < 3; i++)
                {
                    PlayerPrefs.SetInt("m_id" + i, pick[i]);
                    PlayerPrefs.SetInt("m_base" + i, Stat(MissionList[pick[i]].stat));
                    PlayerPrefs.SetInt("m_paid" + i, 0);
                }
                PlayerPrefs.Save();
            }
            var list = new List<Mission>();
            for (int i = 0; i < 3; i++)
            {
                var m = MissionList[Mathf.Clamp(PlayerPrefs.GetInt("m_id" + i, i), 0, MissionList.Length - 1)];
                list.Add(new Mission
                {
                    Stat = m.stat, Text = Loc.F(m.text, m.goal), Goal = m.goal, Reward = m.reward,
                    Done = Mathf.Clamp(Stat(m.stat) - PlayerPrefs.GetInt("m_base" + i, 0), 0, m.goal), Paid = PlayerPrefs.GetInt("m_paid" + i, 0) == 1,
                });
            }
            return list;
        }

        private static void CheckMissions()
        {
            var list = Missions();
            for (int i = 0; i < list.Count; i++)
            {
                if (list[i].Paid || list[i].Done < list[i].Goal) continue;
                PlayerPrefs.SetInt("m_paid" + i, 1);
                Add(list[i].Reward);
                Hud.I?.Medal("emoji_events", "MISSION DONE", list[i].Text, list[i].Reward);
            }
        }

        // ---------------------------------------------------------------- experience

        /// <summary>Earned in the match being played (for the results page).</summary>
        public static int ThisMatch;

        public static void Add(int xp)
        {
            if (xp <= 0) return;
            int before = LevelOf(Xp, out _);
            PlayerPrefs.SetInt("xp", Xp + xp);
            ThisMatch += xp;
            int after = LevelOf(Xp, out _);
            if (after <= before) return;
            string rank = RankName(after);
            bool promoted = rank != RankName(before);
            Hud.I?.Medal("military_tech", promoted ? "PROMOTED" : "LEVEL UP", (promoted ? Loc.T(rank) + "   " : "") + Loc.F("LEVEL {0}", after), 0);
            if (promoted) Voice.Say("promoted");
            PlayerPrefs.Save();
        }

        // ---------------------------------------------------------------- the match

        private static readonly Dictionary<byte, int> streaks = new Dictionary<byte, int>();
        private static readonly HashSet<ushort> counted = new HashSet<ushort>();
        private static bool firstBlood;
        private static float lastKill;
        private static int quick;
        private static byte lastKiller;
        public const float QuickTime = 5f;

        public static void MatchStart()
        {
            streaks.Clear();
            counted.Clear();
            firstBlood = false;
            lastKill = -99f;
            quick = 0;
            lastKiller = Session.NoPlayer;
            ThisMatch = 0;
        }

        private static bool Blast(byte weapon) => weapon == Weapons.Grenade.Id || weapon == Weapons.C4.Id || weapon == Weapons.Barrel.Id || weapon == Weapons.AirStrike.Id;

        /// <summary>A kill told of: the medals of the player on this device, everyone's streaks.</summary>
        public static void OnKill(KillEvent k, Session s)
        {
            bool own = k.Killer == s.LocalId && k.Victim != s.LocalId;
            streaks.TryGetValue(k.Victim, out int victimStreak);
            streaks[k.Victim] = 0;
            if (k.Killer == k.Victim) return;
            streaks.TryGetValue(k.Killer, out int streak);
            streaks[k.Killer] = ++streak;
            bool first = !firstBlood;
            firstBlood = true;
            if (k.Victim == s.LocalId) { lastKiller = k.Killer; quick = 0; return; }
            if (!own) { if (first) Voice.Say("first_blood"); return; }

            string victim = s.Players.TryGetValue(k.Victim, out var v) ? Rtl.Shape(v.Name) : "?";
            var me = s.Local;
            float now = Time.unscaledTime;
            quick = now - lastKill < QuickTime ? quick + 1 : 1;
            lastKill = now;
            int xp = 100;
            string icon = k.Headshot ? "my_location" : "gps_fixed", title = k.Headshot ? "HEADSHOT!" : "ELIMINATED", voice = null;
            Count("kills");
            if (Blast(k.Weapon)) { Count("blasts"); xp += 25; icon = "flash_on"; }
            if (k.Headshot) { Count("heads"); xp += 25; voice = "headshot"; }
            float far = me != null && v != null ? Vector3.Distance(me.Pos, v.Pos) : 0f;
            if (far > 60f && !Blast(k.Weapon)) { Count("long"); xp += 50; title = "LONG SHOT"; victim += "   " + Mathf.RoundToInt(far) + " m"; }
            if (k.Victim == lastKiller) { xp += 25; title = "REVENGE"; icon = "refresh"; voice = "revenge"; lastKiller = Session.NoPlayer; }
            if (victimStreak >= 5) { xp += 50; title = "SHUTDOWN"; icon = "remove"; }
            if (first) { xp += 50; title = "FIRST BLOOD"; icon = "bloodtype"; voice = "first_blood"; }
            if (streak == 5 || streak == 10) { Count("streaks", streak == 5 ? 1 : 0); xp += streak * 20; title = streak == 5 ? "UNSTOPPABLE" : "ONE MAN ARMY"; icon = "military_tech"; voice = "unstoppable"; }
            if (quick == 2) { Count("multi"); xp += 50; title = "DOUBLE KILL"; icon = "leaderboard"; voice = "double_kill"; }
            else if (quick == 3) { xp += 100; title = "TRIPLE KILL"; icon = "leaderboard"; voice = "triple_kill"; }
            else if (quick == 4) { xp += 150; title = "MULTI KILL"; icon = "leaderboard"; voice = "multi_kill"; }
            else if (quick >= 5) { xp += 200; title = "RAMPAGE"; icon = "emoji_events"; voice = "rampage"; }
            if (s.Rule == Rules.GunGame) Count("ladder");
            Hud.I?.Medal(icon, title, victim, xp);
            if (voice != null) Voice.Say(voice);
            Add(xp);
        }

        public static void ZoneTaken(string name)
        {
            Count("zones");
            Hud.I?.Medal("flag", "ZONE TAKEN", name, 150);
            Add(150);
        }

        public static void RoundWon()
        {
            Count("rounds");
            Hud.I?.Medal("emoji_events", "ROUND WON", "", 200);
            Add(200);
        }

        public static void StrikeCalled() => Count("strikes");

        public static void MatchEnd(bool won)
        {
            Count("matches");
            if (won) Count("wins");
            Add(won ? 500 : 200);
            PlayerPrefs.Save();
        }
    }

    /// <summary>The announcer: one line after the other, the freshest few, never over each other.</summary>
    public static class Voice
    {
        private static AudioSource source;
        private static readonly List<(string name, float at)> waiting = new List<(string, float)>();

        public static bool On { get => PlayerPrefs.GetInt("announcer", 1) == 1; set => PlayerPrefs.SetInt("announcer", value ? 1 : 0); }

        public static void Say(string name)
        {
            if (!On || waiting.Exists(w => w.name == name)) return;
            waiting.Add((name, Time.unscaledTime));
            if (waiting.Count > 3) waiting.RemoveAt(0);
        }

        public static void Tick()
        {
            if (source != null && source.isPlaying) return;
            while (waiting.Count > 0)
            {
                var (name, at) = waiting[0];
                waiting.RemoveAt(0);
                if (Time.unscaledTime - at > 3.5f) continue;   // too late to be news
                var clip = Resources.Load<AudioClip>("Audio/say_" + name);
                if (clip == null) continue;
                if (source == null)
                {
                    var go = new GameObject("Announcer");
                    Object.DontDestroyOnLoad(go);
                    source = go.AddComponent<AudioSource>();
                    source.playOnAwake = false;
                    source.spatialBlend = 0f;
                    source.priority = 10;
                }
                source.clip = clip;
                source.volume = 0.85f;
                source.Play();
                return;
            }
        }

        public static void Hush() { waiting.Clear(); if (source != null) source.Stop(); }
    }
}
