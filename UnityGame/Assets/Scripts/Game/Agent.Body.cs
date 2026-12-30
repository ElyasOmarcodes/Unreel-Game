using UnityEngine;

namespace UA
{
    /// <summary>
    /// What a living body does beyond its animation clips, worked out every frame after them: the stock pressed into
    /// the shoulder and the left hand under the fore-end whatever the gun, the feet standing on the ground they are
    /// over (stairs, rubble, slopes), the body leaning into its turns, jolting when hit, kicked by the gun; and, dead,
    /// falling as a weight does (Ragdoll). The walk and the run are the clips' own.
    /// </summary>
    public partial class Agent
    {
        private Transform leftUpper, leftLower, calfRight, calfLeft, footRight, footLeft, rightFingers, leftFingers;

        private void FindLimbs()
        {
            foreach (var t in GetComponentsInChildren<Transform>(true))
                switch (t.name.ToLowerInvariant())
                {
                    case "upperarm_l": leftUpper = t; break;
                    case "lowerarm_l": leftLower = t; break;
                    case "calf_r": calfRight = t; break;
                    case "calf_l": calfLeft = t; break;
                    case "foot_r": footRight = t; break;
                    case "foot_l": footLeft = t; break;
                    case "middle_01_r": rightFingers = t; break;
                    case "middle_01_l": leftFingers = t; break;
                }
            touched = System.Array.FindAll(new[] { pelvisBone, spineBone, chestBone, neckBone, upperArmBone, lowerArmBone, handBone, leftUpper, leftLower, leftHandBone,
                thighBone, thighLeft, calfRight, calfLeft, footRight, footLeft }, t => t != null);
            clean = new Quaternion[touched.Length];
            left = new Quaternion[touched.Length];
            if (Model != null) modelTurn = Model.localRotation;
        }

        // ------------------------------------------------------------------ the clip's own pose

        private Transform[] touched = new Transform[0];
        private Quaternion[] clean, left;
        private Vector3 cleanHips, leftHips;
        private bool marked;

        /// <summary>
        /// A body off the screen (or with its animation stopped) is not posed again by the animator: what was turned
        /// here last frame is taken back first, or it would be turned again and again.
        /// </summary>
        private void TakeBack()
        {
            for (int i = 0; i < touched.Length; i++)
            {
                var now = touched[i].localRotation;
                if (marked && now == left[i]) touched[i].localRotation = clean[i];
                else clean[i] = now;
            }
            if (pelvisBone == null) return;
            if (marked && pelvisBone.localPosition == leftHips) pelvisBone.localPosition = cleanHips;
            else cleanHips = pelvisBone.localPosition;
        }

        private void Leave()
        {
            for (int i = 0; i < touched.Length; i++) left[i] = touched[i].localRotation;
            if (pelvisBone != null) leftHips = pelvisBone.localPosition;
            marked = true;
        }

        // ------------------------------------------------------------------ two bones reaching for a point

        /// <summary>The joint in the middle (elbow, knee) bent towards 'pole' so that the end comes to the target; the end keeps its turn.</summary>
        private static void Reach(Transform a, Transform b, Transform c, Vector3 target, Vector3 pole)
        {
            Vector3 pa = a.position, pb = b.position;
            float upper = (pb - pa).magnitude, lower = (c.position - pb).magnitude;
            var way = target - pa;
            float far = way.magnitude;
            if (far < 1e-3f || upper < 1e-3f || lower < 1e-3f) return;
            var dir = way / far;
            far = Mathf.Clamp(far, Mathf.Abs(upper - lower) + 0.02f, (upper + lower) * 0.998f);
            var bend = Vector3.ProjectOnPlane(pole, dir);
            if (bend.sqrMagnitude < 1e-8f) return;
            bend.Normalize();
            float along = (upper * upper - lower * lower + far * far) / (2f * far);
            float aside = Mathf.Sqrt(Mathf.Max(0f, upper * upper - along * along));
            var held = c.rotation;
            a.rotation = Quaternion.FromToRotation(pb - pa, dir * along + bend * aside) * a.rotation;
            b.rotation = Quaternion.FromToRotation(c.position - b.position, pa + dir * far - b.position) * b.rotation;
            c.rotation = held;
        }

        // ------------------------------------------------------------------ the feet on the ground

        private float plant, footDropL, footDropR, hipsDrop;
        private Vector3 underL = Vector3.up, underR = Vector3.up;

        /// <summary>
        /// Standing (or creeping), each foot on what is under it: up on the step or the rubble, down the slope, the
        /// hips lowered to the lower one. Not while walking or running: those stay as the clips have them.
        /// </summary>
        private void Feet()
        {
            bool can = State != null && State.Grounded && !State.Prone && visible && thighBone != null && thighLeft != null && calfRight != null && calfLeft != null
                       && footRight != null && footLeft != null && pelvisBone != null && Near(24f);
            float speed = new Vector2(animMoveX, animMoveY).magnitude;
            plant = Mathf.MoveTowards(plant, can ? 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.12f, 0.5f, speed)) : 0f, Time.deltaTime * 5f);
            if (plant < 0.01f) { footDropL = footDropR = hipsDrop = 0f; return; }
            float k = 1f - Mathf.Exp(-13f * Time.deltaTime);
            Vector3 atL = footLeft.position, atR = footRight.position;
            footDropL = Mathf.Lerp(footDropL, Under(atL, ref underL, k), k);
            footDropR = Mathf.Lerp(footDropR, Under(atR, ref underR, k), k);
            hipsDrop = Mathf.Lerp(hipsDrop, Mathf.Min(0f, Mathf.Min(footDropL, footDropR)), k);
            if (Mathf.Abs(footDropL) + Mathf.Abs(footDropR) < 0.008f) return;
            Vector3 kneeL = calfLeft.position - (thighLeft.position + atL) / 2f + transform.forward * 0.08f, kneeR = calfRight.position - (thighBone.position + atR) / 2f + transform.forward * 0.08f;
            pelvisBone.position += Vector3.up * (hipsDrop * plant);
            Reach(thighLeft, calfLeft, footLeft, atL + Vector3.up * (footDropL * plant), kneeL);
            Reach(thighBone, calfRight, footRight, atR + Vector3.up * (footDropR * plant), kneeR);
            footLeft.rotation = Quaternion.Slerp(Quaternion.identity, Limit(Quaternion.FromToRotation(Vector3.up, underL), 32f), plant) * footLeft.rotation;
            footRight.rotation = Quaternion.Slerp(Quaternion.identity, Limit(Quaternion.FromToRotation(Vector3.up, underR), 32f), plant) * footRight.rotation;
        }

        private float Under(Vector3 foot, ref Vector3 normal, float k)
        {
            float floor = transform.position.y;
            bool found = Physics.Raycast(new Vector3(foot.x, floor + 0.55f, foot.z), Vector3.down, out var hit, 1.05f, World.EnvMask, QueryTriggerInteraction.Ignore) && hit.normal.y > 0.6f;
            normal = Vector3.Slerp(normal, found ? hit.normal : Vector3.up, k);
            return found ? Mathf.Clamp(hit.point.y - floor, -0.42f, 0.42f) : 0f;
        }

        private bool Near(float metres) => CameraRig.I == null || (CameraRig.I.transform.position - transform.position).sqrMagnitude < metres * metres;

        // ------------------------------------------------------------------ weight: leaning, hits, the gun's kick

        private Quaternion modelTurn = Quaternion.identity;
        private Vector3 wasAt, going, wasGoing, lean;
        private Vector3 jolt, joltSpeed;
        private float kick, kickSpeed;
        private bool tracked;

        /// <summary>The body leans a little into what it does: forwards starting off, back stopping, into a turn (at most 5 degrees).</summary>
        private void LeanOver()
        {
            float dt = Time.deltaTime;
            if (dt < 1e-4f || Model == null) return;
            var moved = (transform.position - wasAt) / dt;
            wasAt = transform.position;
            moved.y = 0f;
            if (!tracked || moved.magnitude > 14f) { tracked = true; going = wasGoing = Vector3.zero; lean = Vector3.zero; return; }   // placed anew
            going = Vector3.Lerp(going, moved, 1f - Mathf.Exp(-9f * dt));
            var pull = (going - wasGoing) / dt;
            wasGoing = going;
            bool upright = State != null && Alive && State.Grounded && !State.Prone;
            lean = Vector3.Lerp(lean, upright ? Vector3.ClampMagnitude(pull * 0.32f, 5f) : Vector3.zero, 1f - Mathf.Exp(-5f * dt));
            var own = transform.InverseTransformDirection(lean);
            Model.localRotation = Quaternion.AngleAxis(own.z, Vector3.right) * Quaternion.AngleAxis(-own.x, Vector3.forward) * modelTurn;
        }

        private struct Blow { public Vector3 Point, Way; public float Force, Time; public bool Blast; }
        private Blow blow = new Blow { Time = -10f };

        /// <summary>Hit there, that way: the body jolts with it, and falls with it if it was the last one.</summary>
        public void Hurt(Vector3 point, Vector3 way, float force, bool blast = false)
        {
            if (Time.time - blow.Time < 0.12f && !blast) force = Mathf.Min(force + blow.Force * 0.5f, 2.2f);   // pellets together
            blow = new Blow { Point = point, Way = way.normalized, Force = force, Time = Time.time, Blast = blast };
            var flat = new Vector3(way.x, 0f, way.z);
            if (flat.sqrMagnitude > 1e-6f) joltSpeed = Vector3.ClampMagnitude(joltSpeed + flat.normalized * (190f * Mathf.Min(force, 1.4f)), 330f);
            if (ragdoll != null) ragdoll.Push(blow.Point, blow.Way, force * 0.5f, blast);
        }

        /// <summary>A shot seen to go into somebody: whoever stands there (or lies there) feels it.</summary>
        public static void Struck(Vector3 point, Vector3 way, WeaponDef gun)
        {
            if (World.I == null) return;
            Agent who = null;
            float best = 1.1f;
            foreach (var a in World.I.Agents.Values)
            {
                if (a == null) continue;
                var body = a.pelvisBone != null ? a.pelvisBone.position : a.Chest;
                float d = new Vector2(body.x - point.x, body.z - point.z).magnitude;
                if (d < best && Mathf.Abs(body.y - point.y) < 1.4f) { best = d; who = a; }
            }
            if (who != null) who.Hurt(point, way, gun.Pellets > 1 ? 0.45f : Mathf.Clamp(gun.Damage / 28f, 0.55f, 1.7f));
        }

        /// <summary>A blast: everybody near is shaken by it, or thrown.</summary>
        public static void Blasted(Vector3 at, float scale)
        {
            if (World.I == null) return;
            foreach (var a in World.I.Agents.Values)
            {
                if (a == null) continue;
                var way = (a.pelvisBone != null ? a.pelvisBone.position : a.Chest) - at;
                float d = way.magnitude, reach = 7.5f * scale;
                if (d < reach) a.Hurt(at, way + Vector3.up * 0.6f, Mathf.Lerp(2.4f, 0.4f, d / reach) * Mathf.Sqrt(scale), true);
            }
        }

        private void Jolt()
        {
            float dt = Mathf.Min(Time.deltaTime, 0.034f);
            joltSpeed += (-150f * jolt - 15f * joltSpeed) * dt;
            jolt += joltSpeed * dt;
            kickSpeed += (-420f * kick - 30f * kickSpeed) * dt;
            kick += kickSpeed * dt;
            if (State == null || State.Prone || chestBone == null || spineBone == null) return;
            float angle = Mathf.Min(jolt.magnitude, 16f);
            if (angle > 0.15f)
            {
                var axis = Vector3.Cross(Vector3.up, jolt).normalized;
                spineBone.rotation = Quaternion.AngleAxis(angle * 0.45f, axis) * spineBone.rotation;
                chestBone.rotation = Quaternion.AngleAxis(angle * 0.55f, axis) * chestBone.rotation;
                if (neckBone != null) neckBone.rotation = Quaternion.AngleAxis(angle * -0.5f, axis) * neckBone.rotation;   // the head stays behind
            }
            // the breath of somebody standing still, the push of the gun
            float turn = plant > 0.5f ? Mathf.Sin(Time.time * 1.7f + Id) * 0.55f : 0f;
            turn -= kick * 2.2f;
            if (Mathf.Abs(turn) > 0.02f) chestBone.rotation = Quaternion.AngleAxis(turn, transform.right) * chestBone.rotation;
        }

        // ------------------------------------------------------------------ the gun at the shoulder

        private struct Grip { public bool Known, Long; public Vector3 Butt, Fore; }   // in the right hand's own space
        private Grip[] grips;
        private float shouldered, supported, reloadUntil = -10f;

        /// <summary>Where the gun's stock ends and where its fore-end is held, measured from its model once.</summary>
        private Grip GripOf(int id)
        {
            if (grips == null) grips = new Grip[WeaponModels.Length];
            if (grips[id].Known) return grips[id];
            var gun = WeaponModels[id].transform;
            var barrel = Muzzles[id];
            Vector3 f = barrel.forward, u = Vector3.ProjectOnPlane(gun.up, f).normalized, o = handBone.position;
            float back = 0f;
            foreach (var m in gun.GetComponentsInChildren<MeshFilter>(true))
            {
                if (m.sharedMesh == null || m.name.ToLowerInvariant().Contains("flash")) continue;
                var b = m.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    var p = m.transform.TransformPoint(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) * 2 - 1, (i & 2) - 1, (i & 4) / 2 - 1)));
                    back = Mathf.Min(back, Vector3.Dot(p - o, f));
                }
            }
            var tip = barrel.position - o;
            float reach = Vector3.Dot(tip, f);
            var side = tip - f * reach;   // from the hand to the barrel's line
            var g = new Grip { Known = true, Long = back < -0.1f && reach > 0.2f };
            g.Butt = handBone.InverseTransformPoint(o + side - u * 0.045f + f * back);
            g.Fore = handBone.InverseTransformPoint(o + side - u * 0.03f + f * Mathf.Clamp(reach * 0.5f, 0.16f, 0.33f));
            return grips[id] = g;
        }

        /// <summary>How the clips hold it: a pistol (0), a rifle (1), the heavy machine gun low at the hip (2).</summary>
        private static int Holding(int id) => Weapons.Get(id).Name == "PKM" ? 2 : Weapons.Get(id).Primary ? 1 : 0;

        /// <summary>
        /// The stock pressed into the hollow of the right shoulder (pushed back a little by every shot), the eye down
        /// to the sights, the left hand under the fore-end: for every long gun, on every body, standing, kneeling or
        /// walking with the gun up.
        /// </summary>
        private void HoldGun()
        {
            bool stage = State == null;   // on the profile's stage: the gun up, straight ahead
            if (stage)
            {
                if (weapon < 0) weapon = 0;   // (the one the body is made with)
                if (Anim != null) Anim.SetInteger(HoldId, Holding(weapon));
            }
            if (weapon < 0 || weapon >= Muzzles.Length || Muzzles[weapon] == null || WeaponModels[weapon] == null || handBone == null || upperArmBone == null || lowerArmBone == null || neckBone == null) return;
            var def = Weapons.Get(weapon);
            var grip = GripOf(weapon);
            bool prone = stage ? Anim != null && Anim.GetBool(ProneId) : State.Prone;
            bool busy = Time.time < reloadUntil || (clipThrow && Time.time - throwStart < 0.85f) || Time.time - throwStart < 0.65f || Time.time - swapStart < 0.6f || syringe != null;
            bool up = grip.Long && def.Primary && !busy && (stage || (Ready > 0.5f && State.MoveY <= 1.2f));
            bool low = def.Name == "PKM";   // held low, at the hip: only the left hand
            shouldered = Mathf.MoveTowards(shouldered, up && !low && !prone ? 1f : 0f, Time.deltaTime * (up ? 7f : 9f));
            supported = Mathf.MoveTowards(supported, up && (!prone || new Vector2(animMoveX, animMoveY).magnitude < 0.2f) ? 1f : 0f, Time.deltaTime * (up ? 7f : 9f));
            var muzzle = Muzzles[weapon];
            if (shouldered > 0.01f)
            {
                float w = Mathf.SmoothStep(0f, 1f, shouldered);
                var aim = stage ? transform.forward : (AimedAt() - muzzle.position).normalized;
                if (stage) handBone.rotation = Quaternion.Slerp(Quaternion.identity, Limit(Quaternion.FromToRotation(muzzle.forward, aim), 60f), w) * handBone.rotation;
                var flat = new Vector3(aim.x, 0f, aim.z).normalized;
                var inwards = neckBone.position - upperArmBone.position;
                inwards.y = 0f;
                var hollow = upperArmBone.position + inwards.normalized * 0.045f + flat * 0.075f + Vector3.up * 0.035f - aim * (kick * 0.035f);
                var wanted = hollow + handBone.position - handBone.TransformPoint(grip.Butt);
                var elbow = lowerArmBone.position - (upperArmBone.position + handBone.position) / 2f;
                Reach(upperArmBone, lowerArmBone, handBone, Vector3.Lerp(handBone.position, wanted, w), elbow.normalized * 0.5f + transform.right * 0.45f - Vector3.up * 0.8f);
                // from its new place the barrel still points at the same spot
                if (!stage) aim = (AimedAt() - muzzle.position).normalized;
                handBone.rotation = Quaternion.Slerp(Quaternion.identity, Limit(Quaternion.FromToRotation(muzzle.forward, aim), 25f), w) * handBone.rotation;
                // the cheek down on the stock
                neckBone.rotation = Quaternion.AngleAxis(-7f * w, aim) * Quaternion.AngleAxis(4f * w, transform.right) * neckBone.rotation;
            }
            if (supported > 0.01f && leftUpper != null && leftLower != null && leftHandBone != null)
            {
                float w = Mathf.SmoothStep(0f, 1f, supported);
                var fore = handBone.TransformPoint(grip.Fore);
                // the wrist behind and under it by the length of the palm
                var palm = leftFingers != null ? leftFingers.position - leftHandBone.position : transform.forward * 0.09f;
                var wrist = fore - palm * 0.9f - Vector3.ProjectOnPlane(Vector3.up, muzzle.forward).normalized * 0.025f;
                var elbow = leftLower.position - (leftUpper.position + leftHandBone.position) / 2f;
                Reach(leftUpper, leftLower, leftHandBone, Vector3.Lerp(leftHandBone.position, wrist, w), elbow.normalized * 0.5f - transform.right * 0.3f - Vector3.up * 0.8f);
            }
        }

        // ------------------------------------------------------------------ falling

        private Ragdoll ragdoll;
        private float deadSince = -1f;

        /// <summary>The body dead: after a moment (the film of the first kill may want it posed) it falls by its own weight.</summary>
        private void Fall()
        {
            if (deadSince < 0f) { deadSince = Time.time; return; }
            if (ragdoll != null || deadSince > 1e8f || Time.time - deadSince < 0.03f) return;
            deadSince = 1e9f;   // decided once
            if (KillCam.Victim == this || Model == null || !Ragdoll.Room || !Near(70f)) return;
            bool struck = Time.time - blow.Time < 1.2f;
            ragdoll = Ragdoll.Drop(this, Model, going);
            if (ragdoll == null) return;
            if (struck) ragdoll.Push(blow.Point, blow.Way, blow.Force, blow.Blast);
            else ragdoll.Push(Chest, -transform.forward * 0.6f + Random.insideUnitSphere * 0.3f, 0.35f, false);
            if (weapon >= 0 && weapon < WeaponModels.Length && WeaponModels[weapon] != null && WeaponModels[weapon].activeSelf)
            {
                ragdoll.LetGo(WeaponModels[weapon], going);
                WeaponModels[weapon].SetActive(false);
            }
        }

        /// <summary>On its feet again (or wanted posed for the film): the clips have the body back.</summary>
        public void Rise()
        {
            deadSince = -1f;
            if (ragdoll == null) return;
            ragdoll.End();
            ragdoll = null;
            marked = false;
            tracked = false;
        }
    }
}
