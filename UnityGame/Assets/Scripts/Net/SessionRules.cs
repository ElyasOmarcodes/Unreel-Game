using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace UA
{
    /// <summary>
    /// The rules a match can be played by (with SIMPLE or ADVANCED weapons, in teams or everyone alone):
    /// BATTLE (the most kills when the time is over), DOMINATION (three zones to take and hold), GUN GAME (every
    /// kill gives the next weapon of the ladder, the first through all of them wins), LAST STAND (one life a
    /// round, a burning ring closes on the map, the last side standing takes the round; three rounds win), STRONGHOLD
    /// (one place that brings points only while one stands in it, and that moves across the map every minute).
    /// </summary>
    public static class Rules
    {
        public const byte Battle = 0, Domination = 1, GunGame = 2, LastStand = 3, Stronghold = 4;
        public const int Count = 5;
        public static readonly string[] Names = { "BATTLE", "DOMINATION", "GUN GAME", "LAST STAND", "STRONGHOLD" };
        public static readonly string[] Goals = { "THE MOST KILLS WINS", "TAKE AND HOLD THE THREE ZONES", "EVERY KILL GIVES THE NEXT WEAPON", "ONE LIFE A ROUND - THE RING CLOSES", "HOLD THE STRONGHOLD - IT MOVES EVERY MINUTE" };
        /// <summary>The weapons of GUN GAME, from easy to hard: the last kills are made with the pistols.</summary>
        public static readonly byte[] Ladder = { 6, 10, 2, 9, 1, 0, 8, 7, 11, 3, 5, 4 };
        public const int RoundsToWin = 3;
        public const float ZoneRadius = 6.5f, ZoneHeight = 3.6f, ZoneTime = 6f;
        public static readonly string[] ZoneNames = { "A", "B", "C" };
        /// <summary>STRONGHOLD: how long it stays in one place, how fast it is taken, how many places it goes round.</summary>
        public const float StrongholdStay = 60f, StrongholdTime = 3.5f;
        public const int StrongholdPlaces = 6;
        public static string ZoneLetter(byte rule, int i) => rule == Stronghold ? "S" : ZoneNames[i % ZoneNames.Length];

        // the rewards of a streak of kills without dying (bits of PlayerState.Rewards)
        public const byte Scan = 1, Strike = 2;
        public const int ScanAt = 3, VestAt = 4, StrikeAt = 5;
        public const float ScanTime = 18f, StrikeDelay = 4.2f, StrikeStep = 0.24f;
        public const int StrikeBombs = 5;

        /// <summary>Points that win DOMINATION and STRONGHOLD before the time is over.</summary>
        public static int ScoreToWin(MatchConfig c) => c.Rule == Stronghold ? Mathf.Clamp(c.Minutes * 24, 72, 720) : Mathf.Clamp(c.Minutes * 40, 120, 1200);
    }

    /// <summary>A zone of DOMINATION: whose it is, who is taking it and how far they are.</summary>
    public class ZoneState
    {
        public Vector3 Pos;
        public short Owner, Taker;    // sides (Session.SideOf), 0 nobody
        public float Progress;        // 0 .. 1 of the taking
        public bool Contested;        // two sides stand in it
        public bool Held;             // host: its owner stands in it, alone
        public float Until;           // STRONGHOLD: when it moves on, on this machine's clock (0: it stays)
    }

    /// <summary>The closing ring of LAST STAND; every machine works out where it is from the same few numbers.</summary>
    public class RingState
    {
        public bool On;
        public Vector3 From, To;
        public float FromRadius, ToRadius;
        public float ShrinkAt, ShrinkEnd;   // on this machine's clock
        public byte Stage;

        public float K(float now) => ShrinkEnd <= ShrinkAt ? 1f : Mathf.Clamp01((now - ShrinkAt) / (ShrinkEnd - ShrinkAt));
        public Vector3 Center(float now) => Vector3.Lerp(From, To, K(now));
        public float Radius(float now) => Mathf.Lerp(FromRadius, ToRadius, K(now));
        /// <summary>How far outside the ring a point is (negative inside).</summary>
        public float Outside(Vector3 p, float now)
        {
            var c = Center(now);
            return new Vector2(p.x - c.x, p.z - c.z).magnitude - Radius(now);
        }
    }

    /// <summary>An air strike called on a place: a jet comes over and drops a row of bombs.</summary>
    public class StrikeState
    {
        public ushort Id;
        public byte Owner;
        public Vector3 Pos;
        public float Heading;
        public float At;        // when the first bomb lands, on this machine's clock
        public int Dropped;     // host only
    }

    public partial class Session
    {
        public readonly List<ZoneState> Zones = new List<ZoneState>();
        public readonly RingState Ring = new RingState();
        public readonly List<StrikeState> Strikes = new List<StrikeState>();
        /// <summary>Sides that see every enemy on the radar, and until when (this machine's clock).</summary>
        public readonly Dictionary<short, float> Scans = new Dictionary<short, float>();
        /// <summary>LAST STAND: the round being played (1 ..), and who won the one before (while the next one waits).</summary>
        public byte Round;
        public short RoundWinner;
        public bool BetweenRounds;
        /// <summary>The time is over and the best two are level: the next point decides.</summary>
        public bool Overtime;
        /// <summary>The side that won before the time was over (0: the time decided).</summary>
        public short Winner;

        public byte Rule => Config.Rule;
        public bool OneLife => Config.Rule == Rules.LastStand;
        public bool StreaksOn => Config.Rule != Rules.GunGame;

        private float rulesTimer, zoneTimer, zoneScoreTimer, ringTimer, nextRoundAt;
        private ushort strikeSeq;
        private bool rulesDirty;

        /// <summary>A side: a team's number, or 100 + the number of a player who fights alone.</summary>
        public static short SideOf(PlayerState p) => (short)(p.Team > 0 ? p.Team : 100 + p.Id);

        public string SideName(short side) => side <= 0 ? "" : side < 100 ? MatchConfig.TeamName(side)
            : Players.TryGetValue((byte)(side - 100), out var p) ? Rtl.Shape(p.Name) : "?";

        public Color SideColor(short side)
        {
            if (side <= 0) return new Color(0.82f, 0.86f, 0.9f);
            if (side < 100) return MatchConfig.TeamColor(side);
            return Players.TryGetValue((byte)(side - 100), out var p) ? World.TeamColor(p, this) : Color.white;
        }

        /// <summary>The points that decide the match, for the side a player is on: kills, zone points, the step on the ladder, rounds won.</summary>
        public int ScoreOf(PlayerState p)
        {
            if (p == null) return 0;
            switch (Rule)
            {
                case Rules.Battle: return p.Team > 0 ? TeamScore[Mathf.Min(p.Team, MatchConfig.MaxTeams)] : p.Kills;
                case Rules.GunGame: return p.Team > 0 ? Players.Values.Where(o => o.Team == p.Team).Max(o => (int)o.Points) : p.Points;
                default: return p.Team > 0 ? TeamScore[Mathf.Min(p.Team, MatchConfig.MaxTeams)] : p.Points;
            }
        }

        public int ScoreOfSide(short side)
        {
            foreach (var p in Players.Values) if (SideOf(p) == side) return ScoreOf(p);
            return 0;
        }

        /// <summary>The sides in the match, the best first.</summary>
        public List<(short side, int score)> Standings() =>
            Players.Values.GroupBy(SideOf).Select(g => (g.Key, ScoreOf(g.First()), g.Sum(p => p.Kills), g.Sum(p => p.DamageDone)))
                .OrderByDescending(x => x.Item2).ThenByDescending(x => x.Item3).ThenByDescending(x => x.Item4).Select(x => (x.Key, x.Item2)).ToList();

        public bool Scanned(PlayerState viewer) => viewer != null && Scans.TryGetValue(SideOf(viewer), out float until) && until > Time.unscaledTime;

        // ------------------------------------------------------------------ host: the match begins

        private void ClearRules()
        {
            Zones.Clear();
            Strikes.Clear();
            Scans.Clear();
            Ring.On = false;
            Round = 0;
            BetweenRounds = false;
            Overtime = false;
            rulesDirty = true;
        }

        private void SetupRules()
        {
            ClearRules();
            Winner = 0;
            RoundWinner = 0;
            zoneTimer = zoneScoreTimer = ringTimer = 0f;
            if (World.I == null) return;
            if (Rule == Rules.Domination) PlaceZones();
            if (Rule == Rules.Stronghold) PlaceStronghold();
            if (Rule == Rules.LastStand) { Round = 1; NewRing(3.5f); }
        }

        /// <summary>Places in the open on the ways of the map, with room to stand in, at least 8 m apart (in no order).</summary>
        private List<Vector3> OpenPlaces()
        {
            var w = World.I.Waypoints;
            var good = new List<Vector3>();
            if (w.Length == 0) return good;
            foreach (int i in Enumerable.Range(0, w.Length).OrderBy(_ => lootRng.Next()))
            {
                if (good.Count >= 60) break;
                var g = Ground(w[i]);
                if (g == null) continue;
                var p = g.Value;
                // open to the sky (seen from afar, and an air strike or a drop can reach it), and room to stand in it
                if (Physics.Raycast(p + Vector3.up * 1.5f, Vector3.up, 60f, World.EnvMask, QueryTriggerInteraction.Ignore)) continue;
                int flat = 0;
                for (int k = 0; k < 8; k++)
                {
                    var q = Ground(p + Quaternion.Euler(0, k * 45f, 0) * Vector3.forward * 3.2f);
                    if (q != null && Mathf.Abs(q.Value.y - p.y) < 1.2f) flat++;
                }
                if (flat < 5 || good.Any(o => (o - p).sqrMagnitude < 8f * 8f)) continue;
                good.Add(p);
            }
            // a map with nothing open enough: any place of its ways
            if (good.Count < 3)
                foreach (int i in Enumerable.Range(0, w.Length).OrderBy(_ => lootRng.Next()).Take(80))
                    if (Ground(w[i]) is Vector3 g && good.All(o => (o - g).sqrMagnitude > 100f)) good.Add(g);
            return good;
        }

        private readonly List<Vector3> strongholds = new List<Vector3>();
        private int strongholdAt;

        /// <summary>
        /// The places the stronghold goes round: the first near the middle of the map, each further one as far as can be
        /// from those chosen before; then in an order that always sends everybody across the map.
        /// </summary>
        private void PlaceStronghold()
        {
            strongholds.Clear();
            strongholdAt = 0;
            var mid = World.I.Center;
            float reach = Mathf.Max(30f, World.I.Radius * 0.8f);
            var good = OpenPlaces();
            if (good.Any(p => Flat(p, mid) < reach)) good.RemoveAll(p => Flat(p, mid) >= reach);
            if (good.Count == 0) return;
            var from = good.OrderBy(p => Flat(p, mid)).First();
            strongholds.Add(from);
            while (strongholds.Count < Rules.StrongholdPlaces)
            {
                var next = good.OrderByDescending(p => strongholds.Min(o => Flat(o, p)) + 0.25f * Flat(strongholds[strongholds.Count - 1], p)).First();
                if (strongholds.Min(o => Flat(o, next)) < 14f) break;
                strongholds.Add(next);
            }
            Zones.Add(new ZoneState { Pos = from, Until = Time.unscaledTime + 3.5f + Rules.StrongholdStay });
            App.Log("strongholds: " + string.Join(" ", strongholds.Select(z => $"({z.x:0},{z.y:0},{z.z:0})")));
        }

        /// <summary>The minute is over: nobody's again, somewhere else.</summary>
        private void MoveStronghold(float now)
        {
            if (Zones.Count == 0 || strongholds.Count == 0) return;
            strongholdAt = (strongholdAt + 1) % strongholds.Count;
            Zones[0] = new ZoneState { Pos = strongholds[strongholdAt], Until = now + Rules.StrongholdStay };
            rulesDirty = true;
            App.Log($"the stronghold moves to ({Zones[0].Pos.x:0},{Zones[0].Pos.z:0})");
        }

        /// <summary>
        /// Three places in the open, on the ways of the map, far from each other and none of them beside a
        /// start point: out of many triples the one furthest apart that still stays round the middle.
        /// </summary>
        private void PlaceZones()
        {
            var mid = World.I.Center;
            var good = OpenPlaces();
            if (good.Count < 3) return;
            float best = float.MinValue;
            int[] pick = { 0, 1, 2 };
            float reach = Mathf.Max(30f, World.I.Radius * 0.75f);
            for (int a = 0; a < good.Count; a++)
                for (int b = a + 1; b < good.Count; b++)
                {
                    float ab = Flat(good[a], good[b]);
                    if (ab < 18f) continue;
                    for (int c = b + 1; c < good.Count; c++)
                    {
                        float near = Mathf.Min(ab, Mathf.Min(Flat(good[b], good[c]), Flat(good[a], good[c])));
                        float far = Mathf.Max(Flat(good[a], mid), Mathf.Max(Flat(good[b], mid), Flat(good[c], mid)));
                        float score = Mathf.Min(near, reach) - 0.8f * Mathf.Max(0f, far - reach);
                        if (score > best) { best = score; pick = new[] { a, b, c }; }
                    }
                }
            // A to C from the west to the east
            foreach (int i in pick.OrderBy(i => good[i].x)) Zones.Add(new ZoneState { Pos = good[i] });
            App.Log("zones: " + string.Join(" ", Zones.Select(z => $"({z.Pos.x:0},{z.Pos.y:0},{z.Pos.z:0})")));
        }

        private static float Flat(Vector3 a, Vector3 b) => new Vector2(a.x - b.x, a.z - b.z).magnitude;

        // the ring's stages: the share of the first radius, the wait before it closes, the time it takes
        private static readonly float[] RingShare = { 1f, 0.6f, 0.34f, 0.17f, 0.07f, 0f };
        private static readonly float[] RingWait = { 22f, 14f, 12f, 10f, 12f };
        private static readonly float[] RingTake = { 18f, 14f, 12f, 9f, 9f };
        private static readonly float[] RingHurt = { 4f, 6f, 9f, 12f, 16f, 20f };
        private float ringFull;

        /// <summary>The whole map inside the ring again (a new round), the first closing after a while.</summary>
        private void NewRing(float delay)
        {
            var mid = World.I.Center;
            var all = World.I.Spawns.Concat(World.I.Waypoints).ToList();
            ringFull = all.Count > 0 ? all.Max(p => Flat(p, mid)) + 6f : 80f;
            Ring.On = true;
            Ring.Stage = 0;
            Ring.From = Ring.To = mid;
            Ring.FromRadius = Ring.ToRadius = ringFull;
            NextStage(Time.unscaledTime + delay);
        }

        /// <summary>The next, smaller ring: somewhere inside the one now, round a place one can stand on.</summary>
        private void NextStage(float now)
        {
            int next = Mathf.Min(Ring.Stage + 1, RingShare.Length - 1);
            Ring.From = Ring.To;
            Ring.FromRadius = Ring.ToRadius;
            Ring.ToRadius = ringFull * RingShare[next];
            float room = Mathf.Max(0f, Ring.FromRadius - Ring.ToRadius);
            var w = World.I.Waypoints;
            for (int tries = 0; tries < 60 && w.Length > 0; tries++)
            {
                var p = w[lootRng.Next(w.Length)];
                if (Flat(p, Ring.From) > room * 0.75f) continue;
                Ring.To = p;
                break;
            }
            Ring.ShrinkAt = now + RingWait[Mathf.Min(Ring.Stage, RingWait.Length - 1)];
            Ring.ShrinkEnd = Ring.ShrinkAt + RingTake[Mathf.Min(Ring.Stage, RingTake.Length - 1)];
            rulesDirty = true;
        }

        // ------------------------------------------------------------------ host: every frame

        private void HostRulesTick(float now)
        {
            if (KillCam.Active) return;
            float dt = Time.unscaledDeltaTime;
            switch (Rule)
            {
                case Rules.Domination: TickZones(dt); break;
                case Rules.Stronghold:
                    if (Zones.Count > 0 && now >= Zones[0].Until && !Overtime) MoveStronghold(now);
                    TickZones(dt);
                    break;
                case Rules.LastStand: TickRounds(now, dt); break;
            }
            TickStrikes(now);
            if (Scans.Count > 0)
                foreach (var side in Scans.Where(x => x.Value < now).Select(x => x.Key).ToList()) { Scans.Remove(side); rulesDirty = true; }
        }

        private void TickZones(float dt)
        {
            if ((zoneTimer += dt) < 0.1f) return;
            float step = zoneTimer;
            zoneTimer = 0f;
            var inside = new Dictionary<short, int>();
            foreach (var z in Zones)
            {
                inside.Clear();
                foreach (var p in Players.Values)
                {
                    if (!p.Alive || Flat(p.Pos, z.Pos) > Rules.ZoneRadius || Mathf.Abs(p.Pos.y - z.Pos.y) > Rules.ZoneHeight) continue;
                    var side = SideOf(p);
                    inside.TryGetValue(side, out int n);
                    inside[side] = n + 1;
                }
                z.Contested = inside.Count > 1;
                z.Held = z.Owner != 0 && inside.Count == 1 && inside.ContainsKey(z.Owner);
                if (inside.Count == 0 || z.Contested && (z.Owner == 0 || inside.ContainsKey(z.Owner)))
                {
                    // nobody there: what was begun is lost again; both there: it stands still
                    if (inside.Count == 0 && z.Progress > 0f) z.Progress = Mathf.Max(0f, z.Progress - 0.12f * step);
                }
                else
                {
                    var most = inside.OrderByDescending(x => x.Value).First();
                    float rate = (1f + 0.5f * Mathf.Min(2, most.Value - 1)) / (Rule == Rules.Stronghold ? Rules.StrongholdTime : Rules.ZoneTime) * step;
                    if (most.Key == z.Owner) z.Progress = Mathf.Max(0f, z.Progress - 2f * rate);
                    else if (z.Taker != most.Key && z.Progress > 0f) z.Progress = Mathf.Max(0f, z.Progress - 2f * rate);
                    else
                    {
                        z.Taker = most.Key;
                        z.Progress += rate;
                        if (z.Progress >= 1f)
                        {
                            z.Owner = most.Key;
                            z.Progress = 0f;
                            z.Taker = 0;
                            App.Log($"zone {Rules.ZoneNames[Zones.IndexOf(z) % 3]} taken by {SideName(z.Owner)}");
                        }
                    }
                }
                if (z.Progress <= 0f) z.Taker = 0;
            }
            rulesDirty = true;
            // every zone held brings a point every second and a half; the stronghold one a second, only to who stands in it alone
            bool strong = Rule == Rules.Stronghold;
            float every = strong ? 1f : 1.5f;
            if ((zoneScoreTimer += step) < every) return;
            zoneScoreTimer -= every;
            foreach (var z in Zones)
            {
                if (z.Owner == 0 || !Players.Values.Any(p => SideOf(p) == z.Owner)) { z.Owner = 0; continue; }
                if (strong && !z.Held) continue;
                AddPoint(z.Owner);
            }
            var top = Standings();
            if (top.Count > 0 && top[0].score >= Rules.ScoreToWin(Config)) { Winner = top[0].side; EndMatch(); }
        }

        private void AddPoint(short side)
        {
            if (side < 100) TeamScore[side]++;
            else if (Players.TryGetValue((byte)(side - 100), out var p)) p.Points++;
        }

        private void TickRounds(float now, float dt)
        {
            if (BetweenRounds)
            {
                if (now < nextRoundAt) return;
                BetweenRounds = false;
                Round++;
                Strikes.Clear();
                Charges.Clear();
                foreach (var p in Players.Values) { p.Streak = 0; p.Rewards = 0; Respawn(p); }
                NewRing(2f);
                rulesDirty = true;
                return;
            }
            // the ring: the next stage when this one is closed; whoever is outside burns
            if (Ring.On)
            {
                if (now >= Ring.ShrinkEnd && Ring.Stage < RingShare.Length - 1)
                {
                    Ring.Stage++;
                    if (Ring.Stage < RingShare.Length - 1) NextStage(now);
                    else { Ring.From = Ring.To; Ring.FromRadius = Ring.ToRadius; rulesDirty = true; }
                }
                if ((ringTimer += dt) >= 0.5f)
                {
                    ringTimer = 0f;
                    foreach (var p in Players.Values.ToList())
                        if (p.Alive && Ring.Outside(p.Pos, now) > 0f)
                            Damage(p, p, Weapons.Fire, false, RingHurt[Mathf.Min(Ring.Stage, RingHurt.Length - 1)] * 0.5f);
                }
            }
            var alive = Players.Values.Where(p => p.Alive && p.Spawned).Select(SideOf).Distinct().ToList();
            int sides = Players.Values.Select(SideOf).Distinct().Count();
            if (alive.Count > (sides < 2 ? 0 : 1)) return;   // (one side alone on the map: a new round when it is down)
            // the last side standing (nobody: the round goes to no one)
            RoundWinner = alive.Count == 1 ? alive[0] : (short)0;
            if (RoundWinner != 0) AddPoint(RoundWinner);
            App.Log($"round {Round} won by {(RoundWinner == 0 ? "nobody" : SideName(RoundWinner))}");
            BetweenRounds = true;
            Ring.On = false;
            nextRoundAt = now + 6f;
            rulesDirty = true;
            if (RoundWinner != 0 && ScoreOfSide(RoundWinner) >= Rules.RoundsToWin) { Winner = RoundWinner; EndMatch(); }
            else if (now >= phaseEnd) EndMatch();
        }

        /// <summary>The time is over. Level at the top: a little more, the next point decides; LAST STAND plays its round to the end.</summary>
        private void HostTimeOver(float now)
        {
            if (Rule == Rules.LastStand) { if (BetweenRounds) EndMatch(); return; }
            var top = Standings();
            bool level = Rule != Rules.GunGame && top.Count > 1 && top[0].score > 0 && top[0].score == top[1].score;
            if (Overtime || !level) { EndMatch(); return; }
            Overtime = true;
            phaseEnd = now + 45f;
            rulesDirty = true;
            App.Log("overtime");
        }

        private void HostOvertime()
        {
            var top = Standings();
            if (top.Count < 2 || top[0].score != top[1].score) EndMatch();
        }

        // ------------------------------------------------------------------ host: kills

        /// <summary>Host: a kill under the rules: the ladder of GUN GAME, the streaks and their rewards.</summary>
        private void RuleKill(PlayerState shooter, PlayerState victim, WeaponDef def)
        {
            victim.Streak = 0;
            victim.Rewards = 0;
            if (shooter == victim)
            {
                // a kill of one's own hand costs a step
                if (Rule == Rules.GunGame && victim.Points > 0) victim.Points--;
                return;
            }
            if (Rule == Rules.GunGame)
            {
                shooter.Points++;
                if (shooter.Points >= Rules.Ladder.Length) { Winner = SideOf(shooter); EndMatch(); return; }
                if (shooter.Alive) Arm(shooter);
                return;
            }
            if (!StreaksOn) return;
            shooter.Streak = (byte)Mathf.Min(250, shooter.Streak + 1);
            int s = shooter.Streak;
            if (s % 10 == Rules.ScanAt) shooter.Rewards |= Rules.Scan;
            if (s % 10 == Rules.VestAt) { shooter.Armor = (byte)Mathf.Max(shooter.Armor, 100); shooter.Health = Mathf.Max(shooter.Health, 100f); }
            if (s % 10 == Rules.StrikeAt || s % 10 == 0) shooter.Rewards |= Rules.Strike;
        }

        /// <summary>GUN GAME: the weapon of the step a player is on, in both hands.</summary>
        private void Arm(PlayerState p)
        {
            byte weapon = Rules.Ladder[Mathf.Clamp(p.Points, 0, Rules.Ladder.Length - 1)];
            p.Primary = p.Secondary = p.Weapon = weapon;
            p.LastPicked = weapon;
            p.PickSeq++;
        }

        // ------------------------------------------------------------------ host: rewards

        /// <summary>Host: a player uses a reward: the radar shows their side every enemy, or a jet bombs the place.</summary>
        private void HostReward(PlayerState p, byte reward, Vector3 at, Vector3 way)
        {
            if (Phase != Phase.Playing || !p.Alive || BetweenRounds || (p.Rewards & reward) == 0) return;
            float now = Time.unscaledTime;
            if (reward == Rules.Scan)
            {
                p.Rewards &= unchecked((byte)~Rules.Scan);
                Scans[SideOf(p)] = now + Rules.ScanTime;
                App.Log($"scan by {p.Name}");
            }
            else if (reward == Rules.Strike)
            {
                // never on someone too far to be seen, nor off the map
                if ((at - p.Pos).magnitude > 260f || World.I == null || Flat(at, World.I.Center) > World.I.Radius * 2.5f + 60f) return;
                p.Rewards &= unchecked((byte)~Rules.Strike);
                way.y = 0f;
                float heading = way.sqrMagnitude > 0.01f ? Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg : lootRng.Next(360);
                // across the way one looks: the row of bombs is seen from the side and stays off the caller
                Strikes.Add(new StrikeState { Id = ++strikeSeq, Owner = p.Id, Pos = at, Heading = heading + 90f, At = now + Rules.StrikeDelay });
                App.Log($"air strike by {p.Name} at ({at.x:0},{at.z:0})");
            }
            rulesDirty = true;
        }

        /// <summary>Host: a bot uses what it has earned.</summary>
        public void BotReward(PlayerState p, Vector3 enemy, bool known)
        {
            if (!IsHost || p.Rewards == 0) return;
            if ((p.Rewards & Rules.Scan) != 0) HostReward(p, Rules.Scan, p.Pos, Vector3.forward);
            else if (known && (enemy - p.Pos).magnitude > 24f) HostReward(p, Rules.Strike, enemy, enemy - p.Pos);
        }

        /// <summary>Host, auto test: a reward as if it had been earned.</summary>
        public void GiveReward(byte reward) { if (IsHost && Local != null) Local.Rewards |= reward; }

        /// <summary>Host, auto test: the ring closes this much sooner.</summary>
        public void TestRing(float sooner) { if (!IsHost) return; Ring.ShrinkAt -= sooner; Ring.ShrinkEnd -= sooner; rulesDirty = true; }

        /// <summary>Host, auto test: the stronghold moves on this much sooner.</summary>
        public void TestStronghold(float sooner) { if (IsHost && Zones.Count > 0 && Zones[0].Until > 0f) { Zones[0].Until -= sooner; rulesDirty = true; } }

        public static Vector3 BombAt(StrikeState s, int i)
        {
            var dir = Quaternion.Euler(0f, s.Heading, 0f) * Vector3.forward;
            var side = new Vector3(dir.z, 0f, -dir.x);
            return s.Pos + dir * ((i - (Rules.StrikeBombs - 1) / 2f) * 7.5f) + side * (Mathf.Sin(s.Id * 2.4f + i * 2.1f) * 1.8f);
        }

        private void TickStrikes(float now)
        {
            for (int k = Strikes.Count - 1; k >= 0; k--)
            {
                var s = Strikes[k];
                while (s.Dropped < Rules.StrikeBombs && now >= s.At + s.Dropped * Rules.StrikeStep)
                {
                    // from the sky down onto the first thing in the way: a roof protects who is under it
                    var from = BombAt(s, s.Dropped) + Vector3.up * 70f;
                    var hit = Physics.Raycast(from, Vector3.down, out var h, 140f, World.EnvMask, QueryTriggerInteraction.Ignore) ? h.point : BombAt(s, s.Dropped);
                    s.Dropped++;
                    Players.TryGetValue(s.Owner, out var by);
                    Blast(hit + Vector3.up * 0.3f, by, Weapons.AirStrike, 9f, 4f, 4);
                    if (Phase != Phase.Playing) return;   // that kill ended the match
                }
                if (now > s.At + 4f) { Strikes.RemoveAt(k); rulesDirty = true; }
            }
        }

        /// <summary>Host: the match stood still (the first kill film): everything on the clock waits with it.</summary>
        private void HoldRules(float seconds)
        {
            Ring.ShrinkAt += seconds;
            Ring.ShrinkEnd += seconds;
            foreach (var z in Zones) if (z.Until > 0f) z.Until += seconds;
            nextRoundAt += seconds;
            foreach (var s in Strikes) s.At += seconds;
            foreach (var side in Scans.Keys.ToList()) Scans[side] += seconds;
            rulesDirty = true;
        }

        // ------------------------------------------------------------------ network

        private void SendRulesTick(float dt)
        {
            if ((rulesTimer -= dt) > 0f && !(rulesDirty && rulesTimer < 0.85f)) return;
            rulesTimer = 1f;
            rulesDirty = false;
            SendRules();
        }

        private void SendRules()
        {
            float now = Time.unscaledTime;
            var w = pw.Begin(Msg.Rules);
            w.Write((byte)((Overtime ? 1 : 0) | (BetweenRounds ? 2 : 0) | (Ring.On ? 4 : 0)));
            w.Write(Round); w.Write(RoundWinner); w.Write(Winner);
            w.Write((byte)Zones.Count);
            foreach (var z in Zones)
            {
                w.Write(z.Pos); w.Write(z.Owner); w.Write(z.Taker);
                w.Write((byte)Mathf.RoundToInt(Mathf.Clamp01(z.Progress) * 255f)); w.Write(z.Contested); w.Write(z.Until > 0f ? Mathf.Max(0.01f, z.Until - now) : 0f);
            }
            if (Ring.On)
            {
                w.Write(Ring.From); w.Write(Ring.To); w.Write(Ring.FromRadius); w.Write(Ring.ToRadius);
                w.Write(Ring.ShrinkAt - now); w.Write(Ring.ShrinkEnd - now); w.Write(Ring.Stage);
            }
            w.Write((byte)Strikes.Count);
            foreach (var s in Strikes)
            {
                w.Write(s.Id); w.Write(s.Owner); w.Write(s.Pos); w.Write(s.Heading); w.Write(s.At - now);
            }
            w.Write((byte)Scans.Count);
            foreach (var x in Scans) { w.Write(x.Key); w.Write(x.Value - now); }
            WriteBreaks(w);
            SendToClients();
        }

        private void ClientOnRules(BinaryReader r)
        {
            float now = Time.unscaledTime;
            byte flags = r.ReadByte();
            Overtime = (flags & 1) != 0;
            BetweenRounds = (flags & 2) != 0;
            bool ring = (flags & 4) != 0;
            Round = r.ReadByte(); RoundWinner = r.ReadInt16(); Winner = r.ReadInt16();
            int n = r.ReadByte();
            while (Zones.Count > n) Zones.RemoveAt(Zones.Count - 1);
            for (int i = 0; i < n; i++)
            {
                if (i >= Zones.Count) Zones.Add(new ZoneState());
                var z = Zones[i];
                z.Pos = r.ReadVector3(); z.Owner = r.ReadInt16(); z.Taker = r.ReadInt16();
                z.Progress = r.ReadByte() / 255f; z.Contested = r.ReadBoolean();
                float stays = r.ReadSingle();
                z.Until = stays > 0f ? now + stays : 0f;
            }
            if (ring)
            {
                Ring.From = r.ReadVector3(); Ring.To = r.ReadVector3(); Ring.FromRadius = r.ReadSingle(); Ring.ToRadius = r.ReadSingle();
                float at = now + r.ReadSingle(), end = now + r.ReadSingle();
                byte stage = r.ReadByte();
                // the times on this clock only move when they really changed (no jitter from packet to packet)
                if (!Ring.On || stage != Ring.Stage || Mathf.Abs(at - Ring.ShrinkAt) > 0.3f) { Ring.ShrinkAt = at; Ring.ShrinkEnd = end; }
                Ring.Stage = stage;
            }
            Ring.On = ring;
            n = r.ReadByte();
            var seen = new HashSet<ushort>();
            for (int i = 0; i < n; i++)
            {
                ushort id = r.ReadUInt16();
                byte owner = r.ReadByte();
                var pos = r.ReadVector3();
                float heading = r.ReadSingle(), left = r.ReadSingle();
                seen.Add(id);
                if (Strikes.All(x => x.Id != id)) Strikes.Add(new StrikeState { Id = id, Owner = owner, Pos = pos, Heading = heading, At = now + left });
            }
            Strikes.RemoveAll(x => !seen.Contains(x.Id));
            Scans.Clear();
            n = r.ReadByte();
            for (int i = 0; i < n; i++) { short side = r.ReadInt16(); Scans[side] = now + r.ReadSingle(); }
            ReadBreaks(r);
        }
    }
}
