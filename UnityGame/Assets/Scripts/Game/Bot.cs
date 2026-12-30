using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace UA
{
    /// <summary>
    /// Host-side AI, played like a person. It finds its way over the map's walk graph (the waypoints and
    /// their links: streets, yards, stairs, ladders and roofs) with A*, so it takes the stairs and the ways
    /// round instead of walking into walls, and it steers off a wall it brushes. It knows where the fight is:
    /// what it sees, the shots it hears and where a hit came from; it hunts an enemy it lost sight of where
    /// it was last seen, goes now and then towards where the enemies are, and runs to cover when badly hurt.
    /// In a fight it mostly stands (or kneels at range) and shoots short bursts, and moves now and then to
    /// another spot, never into a wall or off a roof.
    /// </summary>
    public class Bot : MonoBehaviour
    {
        private Agent agent;
        private CharacterController cc;
        private float verticalSpeed, nextThink, nextFire, reloadEnd, strafeUntil, strafeDir = 1f, reactionAt;
        private float pauseUntil, lookAround, burstLeft;
        private bool repositioning, kneel;
        private int mag, grenades;
        private float nextHeal;
        private float nextGrenade;
        private Agent target;
        private float yaw, pitch;
        private System.Random rng;

        private enum Mode { Patrol, Hunt, Cover }
        private Mode mode;
        private readonly List<int> path = new List<int>();
        private int pathAt, goal = -1;
        private bool run;
        // where an enemy was last seen or heard, and when
        private Vector3 lastKnown;
        private float lastKnownTime = -99f;
        private float lastHealth = 100f, coverUntil;
        // getting stuck: where it was a moment ago
        private Vector3 checkPos;
        private float checkTime;
        private int stuckCount;

        private float Skill => Session.I.Config.BotSkill; // 0 easy, 1 normal, 2 hard
        private const int WallMask = World.EnvMask | (1 << World.FenceLayer);

        private void Awake()
        {
            agent = GetComponent<Agent>();
            cc = GetComponent<CharacterController>();
            rng = new System.Random(Random.Range(0, int.MaxValue));
        }

        private void Start() => OnRespawn();

        public void OnRespawn()
        {
            target = null;
            mag = Weapons.Get(Best(agent.State)).MagSize;
            grenades = Grenade.PerLife;
            nextGrenade = Time.time + Random.Range(4f, 10f);
            yaw = agent.State.Yaw;
            pitch = 0;
            mode = Mode.Patrol;
            path.Clear();
            goal = -1;
            lastKnownTime = -99f;
            lastHealth = agent.State.Health;
            kneel = false;
            stuckCount = 0;
            checkPos = transform.position;
            checkTime = Time.time;
        }

        private void Update()
        {
            var s = Session.I;
            var st = agent.State;
            var world = World.I;
            if (s == null || st == null || world == null || !st.Alive || !cc.enabled) return;
            float dt = Time.deltaTime;
            bool playing = s.Phase == Phase.Playing && !KillCam.Active;
            // the better of its two weapons (ADVANCED: what it found on the map)
            var def = Weapons.Get(Best(st));
            if (def.Id != st.Weapon) { mag = def.MagSize; reloadEnd = 0; }
            st.Weapon = def.Id;
            if (playing && s.Advanced && target == null && Time.time >= nextLoot) TakeLoot(s);
            if (playing && st.Rewards != 0 && Time.time >= nextReward)
            {
                nextReward = Time.time + Random.Range(2f, 5f);
                s.BotReward(st, lastKnown, Time.time - lastKnownTime < 3f && Random.value < 0.35f + 0.2f * Skill);
            }
            // nobody in the sights and a badly wounded team mate next to it: blood for the team mate
            if (playing && target == null && Time.time >= nextHeal && st.Team > 0)
            {
                nextHeal = Time.time + 1f;
                foreach (var a in world.Agents.Values)
                {
                    if (a == null || a == agent || a.State == null || !a.State.Alive || !MatchConfig.Mates(a.State, st) || a.State.Health >= Session.BloodThreshold) continue;
                    if ((a.transform.position - transform.position).sqrMagnitude > Session.HealRange * Session.HealRange) continue;
                    nextHeal = Time.time + Session.BloodCooldown;
                    agent.PlayReload();
                    agent.ShowSyringe(1, 2f);
                    s.BotGiveBlood(agent.Id, a.Id);
                    break;
                }
            }
            if (mag <= 0 && reloadEnd <= 0)
            {
                reloadEnd = Time.time + def.ReloadTime;
                agent.PlayReload();
                Sfx.Step(Weapons.ReloadSound(def), transform.position + Vector3.up, 0.8f, false);
            }
            if (reloadEnd > 0 && Time.time >= reloadEnd) { reloadEnd = 0; mag = def.MagSize; }

            // ---- what it knows: seen, heard, hit
            if (Time.time >= nextThink)
            {
                nextThink = Time.time + 0.25f;
                var previous = target;
                target = FindTarget(s, world);
                if (target != null)
                {
                    Know(target.transform.position);
                    if (target != previous)
                    {
                        reactionAt = Time.time + Mathf.Lerp(1.3f, 0.55f, Skill / 2f) + Random.Range(0f, 0.3f);
                        repositioning = false;
                        strafeUntil = Time.time + Random.Range(1.5f, 3f);
                        if (mode != Mode.Cover) mode = Mode.Patrol;
                    }
                }
                else Listen(s, world);
            }
            if (st.Health < lastHealth - 0.5f)
            {
                // hit: it knows where from (the nearest enemy shooting), and badly hurt it runs for cover
                var shooter = NearestEnemy(s, world, 70f, true);
                if (shooter != null)
                {
                    Know(shooter.transform.position);
                    if (target == null) { lookAround = Angle(shooter.transform.position - transform.position); pauseUntil = 0f; }
                }
                if (st.Health < 40f && mode != Mode.Cover && Random.value < 0.5f + 0.2f * Skill) TakeCover(world);
            }
            lastHealth = st.Health;

            Vector3 move = Vector3.zero;   // where it walks (world, length 0.5 walking, 1 running)
            st.Crouch = false;
            // the ring comes: running from it goes before the fight (it still shoots at who stands in the way)
            bool flee = playing && Duty(s, world);
            if (!playing)
            {
                path.Clear();
            }
            else if (flee && target == null)
            {
                move = Follow(world, 1f);
                if (move != Vector3.zero) Face(move, dt, 260f);
                pitch = Mathf.MoveTowards(pitch, 0, 60f * dt);
            }
            else if (mode == Mode.Cover)
            {
                move = Follow(world, 1f);
                if (move == Vector3.zero)
                {
                    // in cover: down on a knee for a moment, facing where the enemy was, then back to it
                    st.Crouch = true;
                    yaw = Mathf.MoveTowardsAngle(yaw, Angle(lastKnown - transform.position), 200f * dt);
                    if (coverUntil <= 0f) coverUntil = Time.time + Random.Range(2.5f, 4.5f);
                    if (Time.time >= coverUntil) { mode = Mode.Hunt; coverUntil = 0f; path.Clear(); }
                }
                else Face(move, dt, 260f);
            }
            else if (target != null)
            {
                var toTarget = target.Chest - agent.Eye;
                float distance = toTarget.magnitude;
                float wantYaw = Angle(toTarget);
                float wantPitch = Mathf.Asin(Mathf.Clamp(toTarget.y / Mathf.Max(distance, 0.01f), -1f, 1f)) * Mathf.Rad2Deg;
                float turn = Mathf.Lerp(90f, 220f, Skill / 2f) * dt;
                yaw = Mathf.MoveTowardsAngle(yaw, wantYaw, turn);
                pitch = Mathf.MoveTowards(pitch, wantPitch, turn);
                // stand (or kneel at range) and shoot for a while, then a short walk to the side and stop again
                if (Time.time > strafeUntil)
                {
                    repositioning = !repositioning;
                    strafeUntil = Time.time + (repositioning ? Random.Range(0.6f, 1.3f) : Random.Range(1.8f, 4f));
                    strafeDir = Random.value < 0.5f ? -1f : 1f;
                    kneel = !repositioning && distance > 14f && Random.value < 0.3f + 0.15f * Skill;
                }
                var forward = Quaternion.Euler(0, yaw, 0) * Vector3.forward;
                var right = Quaternion.Euler(0, yaw, 0) * Vector3.right;
                float ideal = def.Pellets > 1 ? 8f : def.Scope ? 35f : 16f;
                if (repositioning)
                {
                    // never into a wall or off an edge: the other side then, or only nearer / further
                    var side = right * strafeDir;
                    if (Blocked(side, 1.4f)) { strafeDir = -strafeDir; side = -side; }
                    if (Blocked(side, 1.4f)) side = Vector3.zero;
                    var along = forward * Mathf.Clamp((distance - ideal) / 6f, -0.6f, 1f);
                    if (Blocked(along.normalized, 1.2f)) along = Vector3.zero;
                    var want = side * 0.8f + along;
                    move = want.sqrMagnitude > 0.01f ? want.normalized * 0.5f : Vector3.zero;
                }
                st.Crouch = kneel && !repositioning;
                bool aimed = Mathf.Abs(Mathf.DeltaAngle(yaw, wantYaw)) < 5f;
                if (aimed && !repositioning && Time.time >= reactionAt && Time.time >= nextFire && reloadEnd <= 0 && mag > 0 && distance < def.Range * 0.8f)
                    Shoot(s, def, toTarget, distance);
                // now and then a grenade at a target in the middle distance
                if (grenades > 0 && Time.time >= nextGrenade && distance > 9f && distance < 24f && Time.time >= reactionAt)
                {
                    nextGrenade = Time.time + Random.Range(6f, 14f);
                    if (Random.value < 0.25f + 0.15f * Skill) ThrowAt(s, target.transform.position);
                }
                path.Clear();
            }
            else if (world.Waypoints.Length > 0)
            {
                // no enemy in sight: after the one last seen or heard, else round the map (towards the fight)
                bool hunting = Time.time - lastKnownTime < 12f;
                if (hunting && mode != Mode.Hunt) { mode = Mode.Hunt; path.Clear(); }
                if (!hunting && mode == Mode.Hunt) { mode = Mode.Patrol; path.Clear(); pauseUntil = Time.time + Random.Range(1f, 2.5f); lookAround = yaw + Random.Range(-120f, 120f); }
                if (path.Count == 0 && Time.time >= pauseUntil)
                {
                    int from = Nearest(world, transform.position);
                    int lootGoal = mode == Mode.Hunt ? -1 : LootGoal(s, world);
                    goal = mode == Mode.Hunt ? Nearest(world, lastKnown) : lootGoal >= 0 ? lootGoal : PatrolGoal(s, world, from);
                    run = lootGoal >= 0 || mode == Mode.Hunt || Random.value < (s.Rule == Rules.Stronghold ? 0.8f : 0.45f);
                    if (from >= 0 && goal >= 0) FindPath(world, from, goal);
                }
                if (Time.time < pauseUntil)
                {
                    // now and then a stop to look around
                    yaw = Mathf.MoveTowardsAngle(yaw, lookAround, 60f * dt);
                    if (Mathf.Abs(Mathf.DeltaAngle(yaw, lookAround)) < 2f) lookAround = yaw + Random.Range(-90f, 90f);
                    pitch = Mathf.MoveTowards(pitch, 0, 60f * dt);
                }
                else
                {
                    move = Follow(world, run ? 1f : 0.5f);
                    pitch = Mathf.MoveTowards(pitch, 0, 60f * dt);
                    // close to where the enemy was: look that way, not down the path
                    if (mode == Mode.Hunt && (lastKnown - transform.position).sqrMagnitude < 15f * 15f && world.LineOfSight(agent.Eye, lastKnown + Vector3.up * 1.2f))
                        yaw = Mathf.MoveTowardsAngle(yaw, Angle(lastKnown - transform.position), 220f * dt);
                    else if (move != Vector3.zero) Face(move, dt, 200f);
                    if (path.Count == 0)
                    {
                        if (mode == Mode.Hunt) lastKnownTime = -99f;   // there, and nobody: back to the round
                        if (Random.value < 0.4f) { pauseUntil = Time.time + Random.Range(1.2f, 3.5f); lookAround = yaw + Random.Range(-110f, 110f); }
                    }
                }
            }

            // stuck against something while wanting to go: another way from where it stands, then another goal
            if (move.sqrMagnitude > 0.01f)
            {
                if (Time.time - checkTime > 1.2f)
                {
                    if ((transform.position - checkPos).sqrMagnitude < 0.25f * 0.25f)
                    {
                        stuckCount++;
                        if (stuckCount >= 2) { goal = -1; stuckCount = 0; }
                        int from = Nearest(world, transform.position);
                        path.Clear();
                        if (from >= 0 && goal >= 0) FindPath(world, from, goal);
                    }
                    else stuckCount = 0;
                    checkPos = transform.position;
                    checkTime = Time.time;
                }
            }
            else { checkPos = transform.position; checkTime = Time.time; }

            float pace = Mathf.Min(1f, move.magnitude);
            var dir = move.sqrMagnitude > 1e-4f ? move.normalized : Vector3.zero;
            float speed = (st.Crouch ? LocalPlayer.CrouchSpeed : LocalPlayer.RunSpeed) * def.MoveSpeed * pace;
            if (cc.isGrounded) verticalSpeed = -2f;
            var velocity = dir * speed;
            // up a ladder towards a waypoint above (the ladder routes of the map)
            var ladder = Ladder.At(transform.position + Vector3.up * 0.9f);
            bool climbing = ladder != null && pathAt < path.Count && world.Waypoints[path[pathAt]].y > transform.position.y + 0.4f;
            if (climbing)
            {
                verticalSpeed = ladder.Rate;
                if (transform.position.y < ladder.Top - 0.1f) velocity = ladder.Steer(transform.position, verticalSpeed, 0.3f);
            }
            else verticalSpeed -= 20f * dt;
            cc.Move((velocity + Vector3.up * verticalSpeed) * dt);
            transform.rotation = Quaternion.Euler(0, yaw, 0);

            // the animation: which way it walks against where it faces, and how fast (0.5 walking, 1 running)
            var fwd = Quaternion.Euler(0, yaw, 0) * Vector3.forward;
            var rgt = Quaternion.Euler(0, yaw, 0) * Vector3.right;
            st.MoveX = Vector3.Dot(dir, rgt) * pace;
            st.MoveY = Vector3.Dot(dir, fwd) * pace;
            st.Pos = transform.position;
            st.Yaw = yaw;
            st.Pitch = pitch;
            st.Grounded = cc.isGrounded;
        }

        private static float Angle(Vector3 v) => Mathf.Atan2(v.x, v.z) * Mathf.Rad2Deg;

        private void Face(Vector3 move, float dt, float rate) => yaw = Mathf.MoveTowardsAngle(yaw, Angle(move), rate * dt);

        private void Know(Vector3 where)
        {
            lastKnown = where;
            lastKnownTime = Time.time;
        }

        /// <summary>Shots heard: an enemy firing within 35 m (60 m for a sniper) is placed there.</summary>
        private void Listen(Session s, World world)
        {
            var shooter = NearestEnemy(s, world, 45f, true);
            if (shooter == null) return;
            float d = Vector3.Distance(shooter.transform.position, transform.position);
            bool loud = shooter.State != null && Weapons.Get(shooter.State.Weapon).Scope;
            if (d < 35f || loud && d < 60f) Know(shooter.transform.position);
        }

        private Agent NearestEnemy(Session s, World world, float within, bool firing)
        {
            Agent best = null;
            float bestDistance = within;
            foreach (var other in world.Agents.Values)
            {
                if (other == null || other == agent || other.State == null || !other.State.Alive || !world.IsEnemy(agent.State, other.State, s)) continue;
                if (firing && !other.Firing) continue;
                float d = Vector3.Distance(other.transform.position, transform.position);
                if (d < bestDistance) { best = other; bestDistance = d; }
            }
            return best;
        }

        /// <summary>A wall, a fence or a drop (no ground a step ahead) that way within 'reach'.</summary>
        private bool Blocked(Vector3 dir, float reach)
        {
            if (dir.sqrMagnitude < 1e-4f) return false;
            dir.y = 0;
            dir.Normalize();
            var from = transform.position + Vector3.up * 0.9f;
            if (Physics.SphereCast(from, 0.3f, dir, out _, reach, WallMask, QueryTriggerInteraction.Ignore)) return true;
            var ahead = transform.position + dir * reach + Vector3.up * 0.6f;
            return !Physics.Raycast(ahead, Vector3.down, 1.8f, World.EnvMask, QueryTriggerInteraction.Ignore);
        }

        // ---------------------------------------------------------------- the way

        /// <summary>The nearest waypoint it can walk to straight (nothing in between), else the nearest.</summary>
        private static int Nearest(World world, Vector3 pos)
        {
            var w = world.Waypoints;
            if (w.Length == 0) return -1;
            int nearest = -1, clear = -1;
            float bestAny = float.MaxValue, bestClear = float.MaxValue;
            for (int i = 0; i < w.Length; i++)
            {
                float d = (w[i] - pos).sqrMagnitude + Mathf.Abs(w[i].y - pos.y) * 6f;
                if (d < bestAny) { bestAny = d; nearest = i; }
            }
            for (int i = 0; i < w.Length; i++)
            {
                float d = (w[i] - pos).sqrMagnitude + Mathf.Abs(w[i].y - pos.y) * 6f;
                if (d > 10f * 10f || d >= bestClear) continue;
                if (Physics.Linecast(pos + Vector3.up * 0.9f, w[i] + Vector3.up * 0.9f, WallMask, QueryTriggerInteraction.Ignore)) continue;
                bestClear = d;
                clear = i;
            }
            return clear >= 0 ? clear : nearest;
        }

        private float nextReward, nextDuty, strongGo;
        private Vector3 strongSeen;
        private float nextLoot, openingUntil;
        private ushort openingId;

        /// <summary>How good a weapon is for a bot: its grade (grey 0 .. gold 4); between two of a grade, the primary.</summary>
        private static float Rank(int id) => Tiers.Weapon(id) + (Weapons.Get(id).Primary ? 0.1f : 0f);

        private static byte Best(PlayerState st) => Rank(st.Secondary) > Rank(st.Primary) ? st.Secondary : st.Primary;

        /// <summary>
        /// ADVANCED: what the bot would like from the ground: a weapon of a better grade, a container (a supply
        /// drop from far away, a military crate from a fair way, a supply crate nearby), a better vest; the
        /// better things are worth a longer way.
        /// </summary>
        private LootItem Wanted(Session s, float reach)
        {
            var st = agent.State;
            int have = Tiers.Weapon(Best(st));
            LootItem best = null;
            float bestScore = float.MaxValue;
            foreach (var l in s.Loot)
            {
                float d = Vector3.Distance(l.Pos, transform.position);
                if (d >= reach) continue;
                bool want;
                switch (l.Kind)
                {
                    case LootKind.Weapon: want = Tiers.Weapon(l.Item) > have; break;
                    case LootKind.Crate: want = d < 30f; break;
                    case LootKind.Military: want = d < 45f && have < Tiers.Legendary; break;
                    case LootKind.Airdrop: want = d < 75f; break;
                    case LootKind.Armor: want = l.Item > st.Armor && d < 25f; break;
                    default: want = false; break;   // charges and grenades: the bots do not use them
                }
                if (!want) continue;
                float score = d / (1f + 0.6f * Tiers.Of(l));
                if (score >= bestScore) continue;
                bestScore = score;
                best = l;
            }
            return best;
        }

        private int LootGoal(Session s, World world)
        {
            if (!s.Advanced) return -1;
            var l = Wanted(s, 75f);
            if (l != null) return Nearest(world, l.Pos);
            // a supply drop on its way down not too far off: be there when it lands
            foreach (var d in s.Drops)
                if (!d.Opened && (d.Pos - transform.position).sqrMagnitude < 70f * 70f) return Nearest(world, d.Pos);
            return -1;
        }

        /// <summary>Within reach of something it wants: takes it; a container is opened by staying by it its time.</summary>
        private void TakeLoot(Session s)
        {
            nextLoot = Time.time + 0.25f;
            var l = Wanted(s, Session.PickReach);
            if (l == null) { openingId = 0; return; }
            if (Tiers.Container(l.Kind))
            {
                if (openingId != l.Id) { openingId = l.Id; openingUntil = Time.time + Tiers.OpenTime(l.Kind); agent.PlayReload(); }
                path.Clear();
                if (Time.time < openingUntil) return;
            }
            if (s.BotPickup(agent.Id, l.Id))
            {
                if (!Tiers.Container(l.Kind)) agent.PlayReload();
                path.Clear();
                openingId = 0;
            }
        }

        /// <summary>
        /// Where to go on the round: as often as its skill says, near where an enemy is (it knows roughly
        /// where the fight is), else somewhere else on the map, well away.
        /// </summary>
        private int PatrolGoal(Session s, World world, int from)
        {
            var w = world.Waypoints;
            int task = RuleGoal(s, world);
            if (task >= 0) return task;
            if (Random.value < 0.45f + 0.15f * Skill)
            {
                var enemies = world.Agents.Values.Where(a => a != null && a != agent && a.State != null && a.State.Alive && world.IsEnemy(agent.State, a.State, s)).ToList();
                if (enemies.Count > 0)
                {
                    var e = enemies[rng.Next(enemies.Count)].transform.position;
                    var near = e + new Vector3(Random.Range(-10f, 10f), 0, Random.Range(-10f, 10f));
                    return Nearest(world, near);
                }
            }
            var here = from >= 0 ? w[from] : transform.position;
            for (int tries = 0; tries < 12; tries++)
            {
                int i = rng.Next(w.Length);
                float d = Vector3.Distance(w[i], here);
                if (d > 20f && d < 80f) return i;
            }
            return rng.Next(w.Length);
        }

        /// <summary>
        /// What the rules ask for: DOMINATION and STRONGHOLD, most of the time a zone that is not theirs (the nearer ones rather, each
        /// bot its own liking so they do not all run to one) or a held one to guard; LAST STAND, inside the next ring.
        /// </summary>
        private int RuleGoal(Session s, World world)
        {
            var w = world.Waypoints;
            if (s.Zones.Count > 0 && Random.value < 0.8f)
            {
                short mine = Session.SideOf(agent.State);
                ZoneState best = null;
                float bestScore = float.MaxValue;
                for (int i = 0; i < s.Zones.Count; i++)
                {
                    var z = s.Zones[i];
                    float score = Vector3.Distance(z.Pos, transform.position) * Random.Range(0.6f, 1.5f) + (z.Owner == mine ? 70f : 0f) + ((agent.Id + i) % s.Zones.Count) * 14f;
                    if (score < bestScore) { bestScore = score; best = z; }
                }
                var at = best.Pos + Quaternion.Euler(0, Random.Range(0f, 360f), 0) * Vector3.forward * Random.Range(0f, Rules.ZoneRadius * 0.6f);
                return Nearest(world, at);
            }
            if (s.Ring.On)
            {
                float room = Mathf.Max(3f, s.Ring.ToRadius * 0.75f);
                for (int tries = 0; tries < 60; tries++)
                {
                    int i = rng.Next(w.Length);
                    if (new Vector2(w[i].x - s.Ring.To.x, w[i].z - s.Ring.To.z).magnitude < room) return i;
                }
                return Nearest(world, s.Ring.To);
            }
            return -1;
        }

        /// <summary>In a zone that is still to be taken: it stays there. Outside the ring: into it, whatever else.</summary>
        private bool Duty(Session s, World world)
        {
            if (s.Ring.On)
            {
                float now = Time.unscaledTime;
                bool late = s.Ring.Outside(transform.position, now) > -3f && now >= s.Ring.ShrinkAt - 2f;
                if (late && Time.time >= nextDuty && (goal < 0 || path.Count == 0 || mode != Mode.Patrol))
                {
                    nextDuty = Time.time + 0.6f;
                    int from = Nearest(world, transform.position);
                    goal = RuleGoal(s, world);
                    path.Clear();
                    if (from >= 0 && goal >= 0) FindPath(world, from, goal);
                    mode = Mode.Patrol;
                    run = true;
                    pauseUntil = 0f;
                }
                return late;
            }
            // the stronghold has moved on: after a moment of its own each lets go of the old way and runs for the new place
            if (s.Rule == Rules.Stronghold && s.Zones.Count > 0)
            {
                var at = s.Zones[0].Pos;
                if ((at - strongSeen).sqrMagnitude > 1f)
                {
                    strongSeen = at;
                    strongGo = Time.time + Random.Range(0.6f, 3.5f);
                }
                if (strongGo > 0f && Time.time >= strongGo)
                {
                    strongGo = 0f;
                    if (mode == Mode.Patrol) { path.Clear(); goal = -1; pauseUntil = 0f; }
                }
            }
            foreach (var z in s.Zones)
            {
                if (z.Owner == Session.SideOf(agent.State) && z.Progress <= 0f) continue;
                if (new Vector2(z.Pos.x - transform.position.x, z.Pos.z - transform.position.z).magnitude > Rules.ZoneRadius * 0.8f || Mathf.Abs(z.Pos.y - transform.position.y) > Rules.ZoneHeight) continue;
                pauseUntil = Mathf.Max(pauseUntil, Time.time + 0.4f);
                path.Clear();
                break;
            }
            return false;
        }

        /// <summary>Cover: a waypoint close by that the enemy last known cannot see, reached by the way.</summary>
        private void TakeCover(World world)
        {
            int from = Nearest(world, transform.position);
            if (from < 0) return;
            var w = world.Waypoints;
            var enemyEye = lastKnown + Vector3.up * 1.5f;
            int best = -1;
            float bestScore = float.MaxValue;
            for (int i = 0; i < w.Length; i++)
            {
                float d = Vector3.Distance(w[i], transform.position);
                if (d < 3f || d > 16f) continue;
                if (!Physics.Linecast(enemyEye, w[i] + Vector3.up * 1.1f, World.EnvMask, QueryTriggerInteraction.Ignore)) continue;
                // close, and not towards the enemy
                float score = d + Mathf.Max(0f, 12f - Vector3.Distance(w[i], lastKnown));
                if (score < bestScore) { bestScore = score; best = i; }
            }
            if (best < 0) return;
            FindPath(world, from, best);
            if (path.Count == 0) return;
            mode = Mode.Cover;
            coverUntil = 0f;
            target = null;
        }

        /// <summary>A* over the walk graph (length, plus a little for climbing); the path without its start.</summary>
        private void FindPath(World world, int from, int to)
        {
            path.Clear();
            pathAt = 0;
            var w = world.Waypoints;
            var nb = world.Neighbours;
            if (nb == null || from < 0 || to < 0 || from >= w.Length || to >= w.Length) return;
            if (from == to) { path.Add(to); return; }
            var cost = new Dictionary<int, float> { [from] = 0f };
            var cameFrom = new Dictionary<int, int>();
            var open = new SortedSet<(float f, int node)> { (Vector3.Distance(w[from], w[to]), from) };
            var closed = new HashSet<int>();
            int expanded = 0;
            while (open.Count > 0 && expanded < 4000)
            {
                var (_, node) = open.Min;
                open.Remove(open.Min);
                if (node == to) break;
                if (!closed.Add(node)) continue;
                expanded++;
                foreach (int n in nb[node])
                {
                    if (closed.Contains(n)) continue;
                    float c = cost[node] + Vector3.Distance(w[node], w[n]) + Mathf.Abs(w[n].y - w[node].y) * 0.5f;
                    if (cost.TryGetValue(n, out float old) && old <= c) continue;
                    if (cost.ContainsKey(n)) open.Remove((old + Vector3.Distance(w[n], w[to]), n));
                    cost[n] = c;
                    cameFrom[n] = node;
                    open.Add((c + Vector3.Distance(w[n], w[to]), n));
                }
            }
            if (!cameFrom.ContainsKey(to)) return;
            for (int n = to; n != from; n = cameFrom[n]) path.Add(n);
            path.Reverse();
        }

        /// <summary>
        /// The way along the path at that pace: on to the next point once there, past points it can already
        /// walk straight beyond (no zig-zag over the grid), and off a wall it brushes.
        /// </summary>
        private Vector3 Follow(World world, float pace)
        {
            var w = world.Waypoints;
            var pos = transform.position;
            while (pathAt < path.Count)
            {
                var p = w[path[pathAt]];
                var flat = p - pos;
                flat.y = 0;
                if (flat.magnitude < 1.1f && Mathf.Abs(p.y - pos.y) < 1.8f) { pathAt++; continue; }
                // the one after is straight on and on the same level: cut the corner
                if (pathAt + 1 < path.Count)
                {
                    var q = w[path[pathAt + 1]];
                    if (Mathf.Abs(q.y - pos.y) < 0.4f && Mathf.Abs(p.y - pos.y) < 0.4f
                        && !Physics.SphereCast(pos + Vector3.up * 0.9f, 0.35f, (q - pos).normalized, out _, Vector3.Distance(q, pos), WallMask, QueryTriggerInteraction.Ignore)
                        && Physics.Raycast((pos + q) / 2f + Vector3.up * 0.8f, Vector3.down, 1.6f, World.EnvMask, QueryTriggerInteraction.Ignore))
                    { pathAt++; continue; }
                }
                break;
            }
            if (pathAt >= path.Count) { path.Clear(); return Vector3.zero; }
            var to = w[path[pathAt]] - pos;
            to.y = 0;
            var dir = to.normalized;
            // brushing a wall: slide along it, a little away from it
            if (Physics.SphereCast(pos + Vector3.up * 0.9f, 0.3f, dir, out var hit, 0.9f, WallMask, QueryTriggerInteraction.Ignore))
            {
                var n = hit.normal;
                n.y = 0;
                if (n.sqrMagnitude > 1e-4f)
                {
                    n.Normalize();
                    var slide = Vector3.ProjectOnPlane(dir, n);
                    if (slide.sqrMagnitude > 0.01f) dir = (slide.normalized + n * 0.35f).normalized;
                }
            }
            return dir * pace;
        }

        // ---------------------------------------------------------------- fighting

        /// <summary>Ballistic throw that lands next to the target after a short flight.</summary>
        private void ThrowAt(Session s, Vector3 point)
        {
            grenades--;
            var origin = agent.Eye + transform.forward * 0.4f + Vector3.up * 0.1f;
            var delta = point + Random.insideUnitSphere * (2.5f - Skill) - origin;
            delta.y = point.y - origin.y;
            float time = Mathf.Clamp(delta.magnitude / 13f, 0.6f, 1.6f);
            var velocity = (delta - 0.5f * Physics.gravity * time * time) / time;
            s.BotThrow(agent.Id, origin, velocity);   // the arm swing is played by Grenade.Spawn
        }

        private Agent FindTarget(Session s, World world)
        {
            Agent best = null;
            float bestDistance = 60f;
            foreach (var other in world.Agents.Values)
            {
                if (other == agent || other.State == null || !other.State.Alive || !world.IsEnemy(agent.State, other.State, s)) continue;
                float d = Vector3.Distance(other.transform.position, transform.position);
                if (d >= bestDistance) continue;
                // bots notice what is in front of them, anything close, or the enemy they are after
                var dir = (other.transform.position - transform.position).normalized;
                float facing = Vector3.Dot(dir, transform.forward);
                bool expected = Time.time - lastKnownTime < 6f && Vector3.Distance(other.transform.position, lastKnown) < 12f;
                if (facing < 0.2f && d > 10f && !expected) continue;
                if (!world.LineOfSight(agent.Eye, other.Chest)) continue;
                best = other;
                bestDistance = d;
            }
            return best;
        }

        /// <summary>The bots hold their fire (the automatic test, while it films something up close).</summary>
        public static bool HoldFire;

        private void Shoot(Session s, WeaponDef def, Vector3 toTarget, float distance)
        {
            if (HoldFire) return;
            // short bursts with a pause between them, single shots taken with care
            if (burstLeft <= 0) burstLeft = def.Auto ? Random.Range(3, 6) : 1;
            burstLeft--;
            nextFire = Time.time + 1f / def.FireRate * (def.Auto ? 1.15f : Random.Range(1.6f, 2.6f));
            if (burstLeft <= 0) nextFire += Random.Range(0.7f, 1.5f);
            mag--;
            float error = Mathf.Lerp(5.5f, 2f, Skill / 2f) + distance * 0.025f;
            var dir = Ballistics.Spray(toTarget.normalized, error, rng);
            var origin = agent.Eye;
            s.FireBot(new Shot { Shooter = agent.Id, Weapon = def.Id, Origin = origin, Dir = dir, Seed = rng.Next(), Victim = Session.NoPlayer });
            agent.PlayFire();
            // effects for the host's own screen come from the ShotSeen event; play the sound here
        }
    }
}
