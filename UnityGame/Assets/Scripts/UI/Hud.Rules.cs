using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UI;

namespace UA
{
    /// <summary>
    /// The battle screen's part for the rules: the radar, the zones (at the top and over the ground), the ring's
    /// clock and its warning, medals and experience, the announcements with the announcer's voice, the streak and
    /// its rewards, where a hit came from, and the danger of an air strike close by.
    /// </summary>
    public partial class Hud
    {
        private static readonly Color Gold = new Color(1f, 0.78f, 0.28f);
        private Radar radar;

        private class ZoneMark { public RectTransform Root; public Image Back, Fill; public Text Letter, Small; }
        private readonly List<ZoneMark> zoneTop = new List<ZoneMark>(), zoneWorld = new List<ZoneMark>();
        private RectTransform ruleBox;
        private Text ruleText;
        private Image ringEdge;
        private Text warning;
        private RectTransform dangerMark;
        private Text dangerText;

        // medals: the plate with the icon, its name, who it was; the experience beside the crosshair
        private RectTransform medal;
        private Image medalIcon;
        private Text medalTitle, medalSmall, xpText;
        private struct MedalNews { public string Icon, Title, Small; public int Xp; }
        private readonly Queue<MedalNews> medals = new Queue<MedalNews>();
        private float medalFrom = -99f, medalUntil, xpUntil;
        private int xpShown;

        // announcements: one strip, one after the other
        private struct News { public string Icon, Text, Small, Sound; public Color Color; public float Seconds; }
        private readonly Queue<News> news = new Queue<News>();
        private Image bannerIcon;
        private float bannerFrom, bannerSeconds;

        // the streak: five steps under the weapon
        private RectTransform streakRow;
        private readonly Image[] streakPips = new Image[5];
        private Text streakText;

        // where hits came from
        private readonly List<(RectTransform root, Image arc)> hitArcs = new List<(RectTransform, Image)>();
        private readonly List<(Vector3 from, float until)> hitsFrom = new List<(Vector3, float)>();

        // what was so a moment ago (a change is news)
        private readonly short[] zoneOwner = new short[3];
        private Vector3? strongAt;
        private int ringStage = -1, shownRound;
        private bool wasBetween, wasOvertime, wasScanned, toldMinute, toldLast, wasPlaying;
        private byte hadRewards;
        private readonly HashSet<ushort> strikesTold = new HashSet<ushort>();
        private List<(short side, int score)> standings = new List<(short, int)>();
        private float standingsAt;
        private int aliveSides, aliveMates;

        private static readonly string[] Tips =
        {
            "A CRACKED WALL GIVES WAY TO A GRENADE OR C4 - MAKE YOUR OWN DOOR",
            "THREE KILLS WITHOUT DYING BRING THE RADAR - FIVE AN AIR STRIKE",
            "ENEMIES WHO SHOOT ARE SEEN ON THE RADAR",
            "WALK INTO A WINDOW TO CLIMB THROUGH IT",
            "KNEEL OR LIE DOWN - A SMALLER TARGET AND A STEADIER GUN",
            "A ROOF PROTECTS FROM AN AIR STRIKE",
            "FOUR KILLS WITHOUT DYING BRING A FRESH VEST",
        };

        private void BuildRules()
        {
            radar = new Radar(root);

            ringEdge = UIKit.Img(root, new Color(1f, 0.35f, 0.05f, 0f), UIKit.Soft);
            ringEdge.rectTransform.Fill(-300);
            ringEdge.transform.SetSiblingIndex(1);

            for (int i = 0; i < 4; i++)
            {
                var arcRoot = UIKit.Node(root, "HitFrom").At(0.5f, 0.5f, 0, 0, 0, 0);
                var arc = UIKit.Img(arcRoot, new Color(1f, 0.15f, 0.1f, 0f), UIKit.Ring);
                arc.type = Image.Type.Filled;
                arc.fillMethod = Image.FillMethod.Radial360;
                arc.fillOrigin = (int)Image.Origin360.Top;
                arc.fillClockwise = true;
                arc.fillAmount = 0.14f;
                arc.rectTransform.At(0.5f, 0.5f, 0, 0, 330, 330);
                arc.rectTransform.localRotation = Quaternion.Euler(0, 0, 0.07f * 360f);
                hitArcs.Add((arcRoot, arc));
            }

            // the zones at the top, in the middle
            for (int i = 0; i < 3; i++) zoneTop.Add(MakeZoneMark(root, 62f));
            for (int i = 0; i < 3; i++) { var z = MakeZoneMark(root, 52f); zoneWorld.Add(z); }
            // a line for the other rules: the step on the ladder, the round and the ring's clock
            var box = UIKit.Img(root, new Color(0, 0, 0, 0.5f), UIKit.Rounded);
            ruleBox = box.rectTransform;
            ruleBox.At(0.5f, 1f, 0, -8, 440, 66, 0.5f, 1f);
            ruleText = UIKit.Txt(ruleBox, "", 27, TextAnchor.MiddleCenter).Shadowed();
            ruleText.rectTransform.Fill();
            ruleBox.gameObject.SetActive(false);

            warning = UIKit.Txt(root, "", 46, TextAnchor.MiddleCenter, new Color(1f, 0.55f, 0.2f)).Shadowed();
            warning.fontStyle = FontStyle.Bold;
            warning.rectTransform.At(0.5f, 0.5f, 0, -215, 1200, 60);

            dangerMark = UIKit.Node(root, "Danger");
            dangerMark.sizeDelta = new Vector2(120, 110);
            var bang = UIKit.IconImage(dangerMark, "flash_on", 64, new Color(1f, 0.25f, 0.12f));
            bang.gameObject.AddComponent<Outline>().effectColor = new Color(0, 0, 0, 0.8f);
            bang.rectTransform.At(0.5f, 1f, 0, 0, 64, 64, 0.5f, 1f);
            dangerText = UIKit.Txt(dangerMark, "", 24, TextAnchor.UpperCenter, new Color(1f, 0.5f, 0.35f)).Shadowed();
            dangerText.rectTransform.At(0.5f, 1f, 0, -64, 220, 40, 0.5f, 1f);
            dangerMark.gameObject.SetActive(false);

            // the medal: icon in a gold ring, its name, whose
            medal = UIKit.Node(root, "Medal").At(0.5f, 0.5f, 0, 232, 900, 150);
            var plate = UIKit.Img(medal, new Color(0.04f, 0.05f, 0.06f, 0.75f), UIKit.Circle);
            plate.rectTransform.At(0.5f, 1f, 0, 0, 76, 76, 0.5f, 1f);
            var goldRing = UIKit.Img(plate.transform, Gold, UIKit.Ring);
            goldRing.rectTransform.Fill(-3);
            medalIcon = UIKit.IconImage(plate.transform, "gps_fixed", 46, Gold);
            medalIcon.rectTransform.At(0.5f, 0.5f, 0, 0, 46, 46);
            medalTitle = UIKit.Txt(medal, "", 42, TextAnchor.MiddleCenter, Gold).Shadowed();
            medalTitle.fontStyle = FontStyle.Bold;
            medalTitle.rectTransform.At(0.5f, 1f, 0, -102, 900, 50);
            medalSmall = UIKit.Txt(medal, "", 28, TextAnchor.MiddleCenter).Shadowed();
            medalSmall.rectTransform.At(0.5f, 1f, 0, -138, 900, 36);
            medal.gameObject.SetActive(false);
            xpText = UIKit.Txt(root, "", 38, TextAnchor.MiddleLeft, Gold).Shadowed();
            xpText.fontStyle = FontStyle.Bold;
            xpText.rectTransform.At(0.5f, 0.5f, 120, 34, 260, 50, 0f, 0.5f);

            // the streak
            streakRow = UIKit.Node(root, "Streak").At(0f, 1f, 452, -134, 260, 48, 0f, 1f);
            streakText = UIKit.Txt(streakRow, "STREAK", 18, TextAnchor.UpperLeft, UIKit.Muted).Shadowed();
            streakText.rectTransform.At(0f, 1f, 2, -2, 260, 24, 0f, 1f);
            for (int i = 0; i < 5; i++)
            {
                streakPips[i] = UIKit.Img(streakRow, new Color(1, 1, 1, 0.2f));
                streakPips[i].rectTransform.At(0f, 0f, 2 + i * 48, 6, 43, 9, 0f, 0f);
            }
            fps.rectTransform.At(0f, 1f, 454, -186, 160, 30, 0f, 1f);

            Session.I.ShotSeen += OnShotSeen;
            Session.I.PhaseChanged += OnRulesPhase;
        }

        private void DropRules()
        {
            radar?.Destroy();
            if (Session.I == null) return;
            Session.I.ShotSeen -= OnShotSeen;
            Session.I.PhaseChanged -= OnRulesPhase;
        }

        private static ZoneMark MakeZoneMark(Transform parent, float size)
        {
            var z = new ZoneMark { Root = UIKit.Node(parent, "Zone") };
            z.Root.sizeDelta = new Vector2(size, size);
            z.Back = UIKit.Img(z.Root, new Color(0, 0, 0, 0.6f), UIKit.Circle);
            z.Back.rectTransform.At(0.5f, 0.5f, 0, 0, size, size);
            // who is taking it: a pie of their colour that fills
            z.Fill = UIKit.Img(z.Root, Color.white, UIKit.Circle);
            z.Fill.type = Image.Type.Filled;
            z.Fill.fillMethod = Image.FillMethod.Radial360;
            z.Fill.fillOrigin = (int)Image.Origin360.Top;
            z.Fill.rectTransform.At(0.5f, 0.5f, 0, 0, size, size);
            var rim = UIKit.Img(z.Root, new Color(1, 1, 1, 0.8f), UIKit.Ring);
            rim.rectTransform.At(0.5f, 0.5f, 0, 0, size + 6, size + 6);
            z.Letter = UIKit.Txt(z.Root, "", Mathf.RoundToInt(size * 0.56f), TextAnchor.MiddleCenter, Color.white).Shadowed();
            z.Letter.fontStyle = FontStyle.Bold;
            z.Letter.rectTransform.At(0.5f, 0.5f, 0, 0, size, size);
            z.Small = UIKit.Txt(z.Root, "", 22, TextAnchor.UpperCenter).Shadowed();
            z.Small.rectTransform.At(0.5f, 0f, 0, -4, 260, 30, 0.5f, 1f);
            z.Root.gameObject.SetActive(false);
            return z;
        }

        // ---------------------------------------------------------------- news

        /// <summary>A medal (or anything earned): its icon, its name, a word more, the experience it brings.</summary>
        public void Medal(string icon, string title, string small, int xp)
        {
            medals.Enqueue(new MedalNews { Icon = icon, Title = title, Small = small, Xp = xp });
            while (medals.Count > 5) medals.Dequeue();
        }

        private void Announce(string icon, string text, string small, Color color, float seconds = 3.2f, string sound = null)
        {
            news.Enqueue(new News { Icon = icon, Text = text, Small = small, Color = color, Seconds = seconds, Sound = sound });
            while (news.Count > 3) news.Dequeue();
        }

        private Phase lastPhase;

        private void OnRulesPhase(Phase phase)
        {
            var s = Session.I;
            bool late = phase == Phase.Playing && lastPhase != Phase.Countdown;   // joined in the middle of a match
            lastPhase = phase;
            if (phase == Phase.Countdown || phase == Phase.Lobby || late)
            {
                medals.Clear();
                news.Clear();
                Voice.Hush();
                hitsFrom.Clear();
                strikesTold.Clear();
                xpShown = 0;
                ringStage = -1;
                shownRound = 0;
                wasBetween = wasOvertime = wasScanned = toldMinute = toldLast = false;
                hadRewards = 0;
                System.Array.Clear(zoneOwner, 0, zoneOwner.Length);
                strongAt = null;
                if (phase != Phase.Lobby) Career.MatchStart();
            }
            if (phase == Phase.Playing && s != null)
            {
                ShowCenter("FIGHT!", Rules.Goals[s.Rule % Rules.Count], 2.6f);
                Voice.Say("fight");
            }
        }

        private void OnShotSeen(ShotFx fx)
        {
            var lp = LocalPlayer.I;
            if (lp == null || fx.HitKind != 1 || Session.I.Local == null || !Session.I.Local.Alive) return;
            if ((fx.End - (lp.transform.position + Vector3.up)).sqrMagnitude > 1.7f * 1.7f) return;
            hitsFrom.RemoveAll(h => (h.from - fx.Origin).sqrMagnitude < 9f);
            hitsFrom.Add((fx.Origin, Time.unscaledTime + 1.3f));
            if (hitsFrom.Count > hitArcs.Count) hitsFrom.RemoveAt(0);
        }

        // ---------------------------------------------------------------- every frame

        private void UpdateRules(Session s, PlayerState me, LocalPlayer lp, float now)
        {
            Voice.Tick();
            radar.Update(s, me, now);
            short mine = me != null ? Session.SideOf(me) : (short)0;
            bool playing = s.Phase == Phase.Playing;
            if (now >= standingsAt) { standingsAt = now + 0.25f; standings = s.Standings(); CountAlive(s, mine); }
            Watch(s, me, mine, now, playing);
            Banner(now);
            Medals(now);
            Zones(s, now, playing);
            RuleLine(s, me, now, playing);
            Danger(s, now, playing);

            // the streak
            bool streaks = playing && s.StreaksOn && me != null && me.Alive;
            streakRow.gameObject.SetActive(streaks);
            if (streaks)
            {
                int n = me.Streak % 10 > 5 || me.Streak % 10 == 0 && me.Streak > 0 ? 5 : me.Streak % 10;
                for (int i = 0; i < 5; i++)
                    streakPips[i].color = i < n ? (i >= 4 ? new Color(1f, 0.35f, 0.2f) : i >= 2 ? Gold : Color.white) : new Color(1, 1, 1, 0.18f);
                streakText.text = Loc.T("STREAK") + (me.Streak > 0 ? "  " + me.Streak : "");
            }

            // where hits came from: an arc round the crosshair, towards the shooter
            hitsFrom.RemoveAll(h => now > h.until);
            for (int i = 0; i < hitArcs.Count; i++)
            {
                var (arcRoot, arc) = hitArcs[i];
                bool on = i < hitsFrom.Count && me != null && me.Alive && CameraRig.I != null;
                arc.enabled = on;
                if (!on) continue;
                var d = hitsFrom[i].from - CameraRig.I.transform.position;
                float angle = Mathf.DeltaAngle(CameraRig.I.transform.eulerAngles.y, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg);
                arcRoot.localRotation = Quaternion.Euler(0, 0, -angle);
                arc.color = new Color(1f, 0.15f, 0.1f, 0.85f * Mathf.Clamp01((hitsFrom[i].until - now) / 0.6f));
            }
        }

        private void CountAlive(Session s, short mine)
        {
            var alive = s.Players.Values.Where(p => p.Alive).ToList();
            aliveSides = alive.Select(Session.SideOf).Distinct().Count();
            aliveMates = alive.Count(p => Session.SideOf(p) == mine);
        }

        /// <summary>What has changed since the last look, told with a banner and the announcer.</summary>
        private void Watch(Session s, PlayerState me, short mine, float now, bool playing)
        {
            if (!playing || me == null) { wasPlaying = playing; return; }
            if (!wasPlaying) { wasPlaying = true; hadRewards = me.Rewards; }

            // the stronghold goes somewhere else: whose it was does not count any more
            bool strong = s.Rule == Rules.Stronghold && s.Zones.Count > 0;
            if (strong)
            {
                var z = s.Zones[0];
                if (strongAt == null || (strongAt.Value - z.Pos).sqrMagnitude > 1f)
                {
                    if (strongAt != null)
                    {
                        Voice.Say("strong_moved");
                        Announce("my_location", "THE STRONGHOLD HAS MOVED", "GO TO THE NEW PLACE", Gold, 2.8f);
                    }
                    strongAt = z.Pos;
                    zoneOwner[0] = 0;
                }
            }

            for (int i = 0; i < Mathf.Min(3, s.Zones.Count); i++)
            {
                short owner = s.Zones[i].Owner;
                if (owner == zoneOwner[i]) continue;
                short was = zoneOwner[i];
                zoneOwner[i] = owner;
                string name = strong ? Loc.T("THE STRONGHOLD") : Loc.F("ZONE {0}", Rules.ZoneNames[i]);
                if (owner == mine)
                {
                    Voice.Say(strong ? "strong_won" : "zone_won");
                    var d = me.Pos - s.Zones[i].Pos;
                    d.y = 0;
                    if (me.Alive && d.magnitude <= Rules.ZoneRadius + 1.5f) Career.ZoneTaken(name);
                    else Announce("flag", Loc.After(name, "IS OURS"), "", s.SideColor(owner), 2.2f);
                }
                else if (was == mine) { Voice.Say(strong ? "strong_lost" : "zone_lost"); Announce("flag", Loc.After(name, "IS LOST"), s.SideName(owner), new Color(1f, 0.4f, 0.3f), 2.6f); }
            }

            if (s.Ring.On && !s.BetweenRounds)
            {
                bool closing = now >= s.Ring.ShrinkAt && now < s.Ring.ShrinkEnd;
                if (closing && ringStage != s.Ring.Stage)
                {
                    ringStage = s.Ring.Stage;
                    Voice.Say("ring");
                    Announce("my_location", "THE RING IS CLOSING", "STAY INSIDE IT", new Color(1f, 0.55f, 0.2f), 2.8f, "drop_alarm");
                }
            }
            if (s.OneLife)
            {
                if (s.BetweenRounds && !wasBetween)
                {
                    bool won = s.RoundWinner == mine;
                    if (won) { Career.RoundWon(); Voice.Say("round_won"); }
                    else Voice.Say("round_lost");
                    ShowCenter(s.RoundWinner == 0 ? "NOBODY IS LEFT" : won ? "ROUND WON" : "ROUND LOST",
                        s.RoundWinner == 0 ? "" : s.SideName(s.RoundWinner) + "   " + s.ScoreOfSide(s.RoundWinner) + " / " + Rules.RoundsToWin, 5f);
                }
                wasBetween = s.BetweenRounds;
                if (!s.BetweenRounds && s.Round != shownRound)
                {
                    if (shownRound != 0) { ShowCenter(Loc.F("ROUND {0}", s.Round), "THE LAST SIDE STANDING WINS", 2.4f); Voice.Say("fight"); }
                    shownRound = s.Round;
                    ringStage = -1;
                    toldLast = false;
                }
                if (!s.BetweenRounds && !toldLast && me.Alive && aliveMates == 1 && aliveSides == 2 && s.Players.Count > 2)
                {
                    toldLast = true;
                    Voice.Say("last_man");
                }
            }
            if (s.Overtime && !wasOvertime)
            {
                Voice.Say("overtime");
                Announce("timer", "OVERTIME", "THE NEXT POINT DECIDES", Gold, 3.4f, "drop_alarm");
            }
            wasOvertime = s.Overtime;
            if (!toldMinute && s.TimeLeft < 60f && s.TimeLeft > 50f && !s.Overtime) { toldMinute = true; if (s.Config.Minutes > 1) Voice.Say("one_minute"); }

            foreach (var x in s.Strikes)
            {
                if (!strikesTold.Add(x.Id) || now > x.At) continue;
                bool ours = s.Players.TryGetValue(x.Owner, out var by) && Session.SideOf(by) == mine;
                Voice.Say("strike_in");
                Announce("flash_on", "AIR STRIKE", by != null ? Rtl.Shape(by.Name) : "", ours ? new Color(0.45f, 0.8f, 1f) : new Color(1f, 0.35f, 0.25f), 2.6f, "drop_alarm");
            }
            bool scanned = s.Scanned(me);
            if (scanned && !wasScanned) { Voice.Say("radar"); Announce("visibility", "RADAR ONLINE", "EVERY ENEMY IS ON THE RADAR", new Color(0.45f, 0.9f, 0.6f), 2.4f); }
            wasScanned = scanned;
            int fresh = me.Rewards & ~hadRewards;
            if ((fresh & Rules.Strike) != 0) { Voice.Say("strike_ready"); Announce("flash_on", "AIR STRIKE READY", "AIM AT A PLACE AND PRESS THE BUTTON", Gold, 3.2f, "ui_confirm"); }
            else if ((fresh & Rules.Scan) != 0) Announce("visibility", "RADAR READY", "PRESS THE BUTTON TO SEE EVERY ENEMY", Gold, 2.8f, "ui_confirm");
            hadRewards = me.Rewards;
        }

        private void Banner(float now)
        {
            if (now >= dropBannerUntil && news.Count > 0)
            {
                var n = news.Dequeue();
                bannerFrom = now;
                bannerSeconds = n.Seconds;
                dropBannerUntil = now + n.Seconds;
                bannerIcon.sprite = UIKit.Icon(n.Icon);
                bannerIcon.color = n.Color;
                dropBanner.GetComponent<Outline>().effectColor = new Color(n.Color.r, n.Color.g, n.Color.b, 0.9f);
                dropBannerText.color = Color.Lerp(n.Color, Color.white, 0.2f);
                dropBannerText.text = $"<b>{Loc.T(n.Text)}</b>" + (string.IsNullOrEmpty(n.Small) ? "" : $"\n<size=24><color=#e8e0c8>{Loc.T(n.Small)}</color></size>");
                if (n.Sound != null) Sfx.Play(Sfx.Has(n.Sound) ? n.Sound : "ui_confirm", 0.55f);
            }
            bool on = now < dropBannerUntil;
            if (dropBanner.gameObject.activeSelf != on) dropBanner.gameObject.SetActive(on);
            if (!on) return;
            // in and out softly
            float a = Mathf.Clamp01((dropBannerUntil - now) / 0.4f) * Mathf.Clamp01((now - bannerFrom) / 0.18f);
            dropBanner.localScale = Vector3.one * Mathf.Lerp(1.12f, 1f, Mathf.Clamp01((now - bannerFrom) / 0.22f));
            foreach (var g in dropBanner.GetComponentsInChildren<Graphic>()) g.canvasRenderer.SetAlpha(a);
        }

        private void Medals(float now)
        {
            // the next one: at once when nothing is shown, a little sooner when more are waiting
            if (medals.Count > 0 && (now >= medalUntil || now - medalFrom > 0.95f))
            {
                var m = medals.Dequeue();
                medalFrom = now;
                medalUntil = now + 2f;
                medalIcon.sprite = UIKit.Icon(m.Icon);
                medalTitle.text = Loc.T(m.Title);
                medalSmall.text = m.Small;
                if (m.Xp > 0) { xpShown = now < xpUntil ? xpShown + m.Xp : m.Xp; xpUntil = now + 1.9f; }
                Sfx.Play(Sfx.Has("medal") ? "medal" : "pickup", 0.5f);
            }
            bool on = now < medalUntil;
            if (medal.gameObject.activeSelf != on) medal.gameObject.SetActive(on);
            if (on)
            {
                float t = now - medalFrom, a = Mathf.Clamp01((medalUntil - now) / 0.35f) * Mathf.Clamp01(t / 0.08f);
                // a hard stamp: in large, a little too small, then right
                float k = t < 0.12f ? Mathf.Lerp(1.7f, 0.94f, t / 0.12f) : Mathf.Lerp(0.94f, 1f, Mathf.Clamp01((t - 0.12f) / 0.1f));
                medal.localScale = Vector3.one * k;
                foreach (var g in medal.GetComponentsInChildren<Graphic>()) g.canvasRenderer.SetAlpha(a);
            }
            float left = xpUntil - now;
            xpText.enabled = left > 0f;
            if (left > 0f)
            {
                xpText.text = "+" + xpShown + " XP";
                xpText.color = new Color(Gold.r, Gold.g, Gold.b, Mathf.Clamp01(left / 0.4f));
            }
        }

        private void Zones(Session s, float now, bool playing)
        {
            bool on = playing && s.Zones.Count > 0;
            var cam = CameraRig.I != null ? CameraRig.I.Cam : null;
            float scale = 1080f / Mathf.Max(1, Screen.height), wide = Screen.width * scale;
            for (int i = 0; i < 3; i++)
            {
                bool here = on && i < s.Zones.Count;
                if (zoneTop[i].Root.gameObject.activeSelf != here) zoneTop[i].Root.gameObject.SetActive(here);
                bool world = here && cam != null;
                Vector2 at = default;
                float dist = 0f;
                if (world)
                {
                    var p = s.Zones[i].Pos + Vector3.up * 3.4f;
                    var screen = cam.WorldToScreenPoint(p);
                    dist = Vector3.Distance(cam.transform.position, p);
                    at = new Vector2(screen.x, screen.y) * scale;
                    if (screen.z < 0f) at = new Vector2(wide - at.x, 150f);
                    at = new Vector2(Mathf.Clamp(at.x, 80f, wide - 80f), Mathf.Clamp(at.y, 150f, 1080f - 190f));
                }
                if (zoneWorld[i].Root.gameObject.activeSelf != world) zoneWorld[i].Root.gameObject.SetActive(world);
                if (!here) continue;
                var z = s.Zones[i];
                foreach (var m in new[] { zoneTop[i], zoneWorld[i] })
                {
                    var own = z.Owner != 0 ? s.SideColor(z.Owner) : new Color(0.12f, 0.14f, 0.16f);
                    float pulse = z.Contested ? 0.6f + 0.4f * Mathf.Abs(Mathf.Sin(now * 5f)) : 1f;
                    m.Back.color = new Color(own.r * pulse, own.g * pulse, own.b * pulse, 0.78f);
                    m.Fill.fillAmount = z.Progress;
                    var taker = s.SideColor(z.Taker);
                    m.Fill.color = new Color(taker.r, taker.g, taker.b, 0.95f);
                    m.Letter.text = Rules.ZoneLetter(s.Rule, i);
                }
                // the three signs in a row; the stronghold's one at the left end of the line that tells of it
                if (s.Rule == Rules.Stronghold) zoneTop[i].Root.At(0.5f, 1f, -182f, -41f, 52, 52);
                else zoneTop[i].Root.At(0.5f, 1f, (i - 1) * 104f, -44f, 62, 62);
                if (!world) continue;
                zoneWorld[i].Root.anchorMin = zoneWorld[i].Root.anchorMax = Vector2.zero;
                zoneWorld[i].Root.anchoredPosition = at;
                zoneWorld[i].Small.text = Mathf.RoundToInt(dist) + " m";
                // near the crosshair, and when standing in it: faint, not in the way of the aim
                float away = (at - new Vector2(wide * 0.5f, 540f)).magnitude;
                float a = Mathf.Lerp(0.25f, 0.95f, Mathf.Clamp01((away - 60f) / 140f));
                foreach (var g in zoneWorld[i].Root.GetComponentsInChildren<Graphic>()) g.canvasRenderer.SetAlpha(a);
            }
        }

        private void RuleLine(Session s, PlayerState me, float now, bool playing)
        {
            string line = null;
            if (playing && me != null)
            {
                if (s.Rule == Rules.GunGame)
                {
                    int step = Mathf.Min(me.Points, Rules.Ladder.Length - 1);
                    line = Loc.Pair("LEVEL", $"<b>{step + 1}</b> / {Rules.Ladder.Length}")
                        + (step + 1 < Rules.Ladder.Length ? "\n<size=20><color=#b8c0c8>" + Loc.Pair("NEXT", Weapons.Get(Rules.Ladder[step + 1]).Name) + "</color></size>" : "\n<size=20><color=#ffb040>" + Loc.T("THE LAST WEAPON") + "</color></size>");
                }
                else if (s.Rule == Rules.Stronghold && s.Zones.Count > 0)
                {
                    var z = s.Zones[0];
                    float left = Mathf.Max(0f, z.Until - now);
                    short mine = Session.SideOf(me);
                    string state = z.Contested ? "<color=#ffb040>" + Loc.T("CONTESTED") + "</color>" : z.Owner == 0 ? "<color=#b8c0c8>" + Loc.T("NOBODY HOLDS IT") + "</color>"
                        : "<color=#" + ColorUtility.ToHtmlStringRGB(s.SideColor(z.Owner)) + ">" + (z.Owner == mine ? Loc.T("YOU HOLD IT") : s.SideName(z.Owner)) + "</color>";
                    line = state + "\n<size=21>" + (s.Overtime ? "" : (left < 10f ? "<color=#ff8040>" : "") + Loc.Pair("IT MOVES IN", Clock(left)) + (left < 10f ? "</color>" : "")) + "</size>";
                }
                else if (s.Rule == Rules.LastStand)
                {
                    float left = now < s.Ring.ShrinkAt ? s.Ring.ShrinkAt - now : s.Ring.ShrinkEnd - now;
                    string ringLine = !s.Ring.On ? "" : now < s.Ring.ShrinkAt ? Loc.Pair("THE RING CLOSES IN", Clock(left)) : now < s.Ring.ShrinkEnd ? "<color=#ff8040>" + Loc.Pair("CLOSING", Clock(left)) + "</color>" : "";
                    int alive = 0;
                    foreach (var p in s.Players.Values) if (p.Alive) alive++;
                    line = Loc.F("ROUND {0}", Mathf.Max(1, s.Round)) + "     " + Loc.Pair("ALIVE", "<b>" + alive + "</b>") + "\n<size=21>" + ringLine + "</size>";
                }
            }
            bool on = line != null;
            if (ruleBox.gameObject.activeSelf != on) ruleBox.gameObject.SetActive(on);
            if (on) ruleText.text = line;

            // outside the ring: the way back, and the edge of the screen burning
            float outside = playing && s.Ring.On && me != null && me.Alive ? s.Ring.Outside(me.Pos, now) : -1f;
            bool burning = outside > 0f;
            float soon = playing && s.Ring.On && me != null && me.Alive && now >= s.Ring.ShrinkAt - 6f
                ? new Vector2(me.Pos.x - s.Ring.To.x, me.Pos.z - s.Ring.To.z).magnitude - s.Ring.ToRadius : -1f;
            var glow = ringEdge.color;
            glow.a = Mathf.MoveTowards(glow.a, burning ? 0.5f + 0.15f * Mathf.Sin(now * 7f) : 0f, Time.unscaledDeltaTime * 2f);
            ringEdge.color = glow;
            warning.text = burning ? Loc.F("YOU ARE BURNING - BACK INTO THE RING   {0} m", Mathf.CeilToInt(outside))
                : soon > 0f ? Loc.F("THE NEXT RING IS {0} m AWAY", Mathf.CeilToInt(soon)) : "";
            warning.color = burning ? new Color(1f, 0.45f, 0.15f, 0.75f + 0.25f * Mathf.Sin(now * 8f)) : new Color(1f, 0.8f, 0.5f, 0.85f);
            warning.fontSize = burning ? 44 : 32;
        }

        private static string Clock(float left)
        {
            int n = Mathf.Max(0, Mathf.CeilToInt(left));
            return $"{n / 60}:{n % 60:00}";
        }

        /// <summary>An air strike about to land close by: its place on the screen and a warning.</summary>
        private void Danger(Session s, float now, bool playing)
        {
            var cam = CameraRig.I != null ? CameraRig.I.Cam : null;
            StrikeState near = null;
            float best = 34f;
            if (playing && cam != null && LocalPlayer.I != null)
                foreach (var x in s.Strikes)
                {
                    if (now > x.At + 1.4f) continue;
                    float d = Vector3.Distance(x.Pos, LocalPlayer.I.transform.position);
                    if (d < best) { best = d; near = x; }
                }
            bool on = near != null;
            if (dangerMark.gameObject.activeSelf != on) dangerMark.gameObject.SetActive(on);
            if (!on) return;
            float scale = 1080f / Mathf.Max(1, Screen.height), wide = Screen.width * scale;
            var screen = cam.WorldToScreenPoint(near.Pos + Vector3.up * 1.5f);
            var at = new Vector2(screen.x, screen.y) * scale;
            if (screen.z < 0f) at = new Vector2(wide - at.x, 200f);
            dangerMark.anchorMin = dangerMark.anchorMax = Vector2.zero;
            dangerMark.anchoredPosition = new Vector2(Mathf.Clamp(at.x, 120f, wide - 120f), Mathf.Clamp(at.y, 220f, 1080f - 260f));
            dangerMark.localScale = Vector3.one * (1f + 0.18f * Mathf.Abs(Mathf.Sin(now * 9f)));
            dangerText.text = Loc.T("TAKE COVER") + "  " + Mathf.RoundToInt(best) + " m";
        }

        /// <summary>The points at the top right: my side's and the best of the others'.</summary>
        private void Scores(Session s, PlayerState me)
        {
            if (me == null || standings.Count == 0) { scoreBlue.text = scoreRed.text = ""; return; }
            short mine = Session.SideOf(me);
            int place = standings.FindIndex(x => x.side == mine);
            var rival = standings.FirstOrDefault(x => x.side != mine);
            string Short(short side) => side < 100 ? "T" + side : side == mine ? Loc.T("ME") : Loc.T("BEST");
            scoreBlue.text = Short(mine) + "  " + s.ScoreOf(me);
            scoreBlue.color = mine < 100 ? s.SideColor(mine) : place == 0 ? Gold : UIKit.Blue;
            scoreRed.text = rival.side != 0 ? Short(rival.side) + "  " + rival.score : "-";
            scoreRed.color = rival.side is > 0 and < 100 ? s.SideColor(rival.side) : UIKit.Red;
        }

        private string DeathLine(Session s) => s.OneLife ? Loc.T("OUT UNTIL THE NEXT ROUND") : Loc.T("respawning...");

        private string CountdownLine(Session s) =>
            Loc.T(Rules.Names[s.Rule % Rules.Count]) + "  -  " + Loc.T(Rules.Goals[s.Rule % Rules.Count]) + "\n<size=26><color=#c8b890>" + Loc.T(Tips[(s.Config.Map * 7 + s.Players.Count + s.Rule) % Tips.Length]) + "</color></size>";
    }
}
