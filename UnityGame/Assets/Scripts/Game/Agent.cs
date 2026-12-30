using UnityEngine;

namespace UA
{
    /// <summary>
    /// One player in the match: the animated mannequin, its weapons and hitboxes. Driven by the local
    /// player controller, by a bot (on the host) or by the network snapshots (everyone else).
    /// </summary>
    public partial class Agent : MonoBehaviour
    {
        [Header("Set up by the editor")]
        public Animator Anim;
        public Transform Model;
        public Transform Head;
        public GameObject[] WeaponModels = new GameObject[Weapons.Count];
        public Transform[] Muzzles = new Transform[Weapons.Count];
        public Renderer[] TeamRenderers = new Renderer[0];
        public Renderer[] AllRenderers = new Renderer[0];
        public Hitbox[] Hitboxes = new Hitbox[0];
        public CharacterController Controller;
        [Tooltip("Realistic characters: light and dark skin (material named Skin_*) on these renderers")]
        public Material[] Skins = new Material[0];
        public Renderer[] SkinRenderers = new Renderer[0];
        [Tooltip("Every piece of clothing and gear; SetLook shows the ones the look picks")]
        public OutfitPart[] Parts = new OutfitPart[0];
        /// <summary>The body itself (skin, eyes, brows): hidden under a ready-made character of the pack.</summary>
        public GameObject[] BaseBody = new GameObject[0];
        [Tooltip("The bones of the body standing straight, as it was modelled (turns from the root), and which way it looks: a falling body's joints are made so")]
        public Transform[] RestBones = new Transform[0];
        public Quaternion[] RestTurns = new Quaternion[0];
        public Vector3 RestFacing = Vector3.forward;

        /// <summary>One wardrobe piece: shown when the look's value in Slot is one of Mask (and in Slot2 one of Mask2).</summary>
        [System.Serializable]
        public class OutfitPart
        {
            public GameObject Object;
            public Wardrobe.Slot Slot;
            public int Mask;
            public bool HasSecond;
            public Wardrobe.Slot Slot2;
            public int Mask2;
            [Tooltip("Colour chosen by this slot of the look: a material per colour (camo) or a tint")]
            public bool Coloured;
            public Wardrobe.Slot ColorSlot;
            public Material[] Materials = new Material[0];
            public Color[] Colors = new Color[0];
        }

        public byte Id { get; private set; }
        public bool Alive { get; private set; } = true;
        public PlayerState State { get; private set; }
        public bool IsLocal { get; private set; }

        private byte spawnSeq;
        /// <summary>The host has placed this player anew and the body is not there yet (Sync moves it).</summary>
        public bool SpawnPending => State != null && State.SpawnSeq != spawnSeq;
        private int weapon = -1;
        private bool visible = true;
        private float animMoveX, animMoveY;
        private static readonly int MoveXId = Animator.StringToHash("MoveX");
        private static readonly int MoveYId = Animator.StringToHash("MoveY");
        private static readonly int CrouchId = Animator.StringToHash("Crouch");
        private static readonly int GroundedId = Animator.StringToHash("Grounded");
        private static readonly int DeadId = Animator.StringToHash("Dead");
        private static readonly int PitchId = Animator.StringToHash("Pitch");
        private static readonly int HoldId = Animator.StringToHash("Hold");
        private static readonly int ProneId = Animator.StringToHash("Prone");
        private bool proneBox;
        private static readonly int FireId = Animator.StringToHash("Fire");
        private static readonly int ReloadId = Animator.StringToHash("Reload");

        /// <summary>Where the local player's crosshair points this frame (others aim along their yaw / pitch).</summary>
        [System.NonSerialized] public Vector3? AimPoint;
        private Transform leftHandBone, chestBone, handBone, upperArmBone, lowerArmBone, thighBone, thighLeft, pelvisBone, spineBone, neckBone;
        // the other weapon of the loadout, carried: a rifle slung across the back, a pistol at the hip
        private GameObject backCopy;
        private int backId = -1;
        private float swapStart = -10f;
        private float throwStart = -10f, stepTimer;
        private int stepIndex;
        private static readonly int CadenceId = Animator.StringToHash("Cadence");

        public Transform Muzzle => weapon >= 0 && Muzzles[weapon] != null ? Muzzles[weapon] : Head;
        public Vector3 Eye => transform.position + Vector3.up * (State == null ? 1.6f : State.Prone ? 0.45f : State.Crouch ? 1.15f : 1.6f);
        public Vector3 Chest => transform.position + Vector3.up * (State == null ? 1.25f : State.Prone ? 0.3f : State.Crouch ? 0.85f : 1.25f);

        private void Awake()
        {
            foreach (var t in GetComponentsInChildren<Transform>(true))
            {
                string n = t.name.ToLowerInvariant();
                if (n == "spine_03") chestBone = t;
                else if (n == "hand_r") handBone = t;
                else if (n == "hand_l") leftHandBone = t;
                else if (n == "upperarm_r") upperArmBone = t;
                else if (n == "lowerarm_r") lowerArmBone = t;
                else if (n == "thigh_r") thighBone = t;
                else if (n == "thigh_l") thighLeft = t;
                else if (n == "pelvis") pelvisBone = t;
                else if (n == "spine_01") spineBone = t;
                else if (n == "neck_01") neckBone = t;
            }
            // the body standing (as the prefab was saved): the root's turn and the carry points in the chest's
            // and the thigh's own space, so a gun made carried while lying or crouching still sits on the back
            FindLimbs();
            if (chestBone != null) { chestToRoot = Quaternion.Inverse(chestBone.rotation) * transform.rotation; backPoint = chestBone.InverseTransformPoint(chestBone.position - transform.forward * 0.24f - transform.up * 0.05f); }
            if (thighBone != null) { thighToRoot = Quaternion.Inverse(thighBone.rotation) * transform.rotation; hipPoint = thighBone.InverseTransformPoint(transform.position + transform.up * 0.92f + transform.right * 0.2f - transform.forward * 0.02f); }
        }

        private Quaternion chestToRoot = Quaternion.identity, thighToRoot = Quaternion.identity;
        private Vector3 backPoint, hipPoint;

        /// <summary>
        /// After the animation: turn the chest most of the way and the right hand the rest, so the
        /// barrel points exactly at the aim point and the bullets visibly leave the muzzle towards it.
        /// </summary>
        private void LateUpdate()
        {
            if (State != null && !Alive)
            {
                Fall();
                HoldSyringe();
                return;
            }
            TakeBack();
            LeanOver();
            Upright();
            Feet();
            Jolt();
            CarryArms();
            AimArms();
            HoldGun();
            SwapArm();
            ThrowArm();
            Leave();
            HoldSyringe();
            FitBodyHitbox();
        }

        /// <summary>
        /// Standing straighter than the clips hold it: the hips tucked under (the seat not pushed out behind,
        /// the legs kept where they were) and a back bent far over the gun brought up part of the way (the
        /// shoulders not rounded out behind); the aim is set right after this by AimArms.
        /// </summary>
        private void Upright()
        {
            // also on the profile's stage and the test rows (no player there: the animator says if lying down)
            bool prone = State != null ? State.Prone : Anim != null && Anim.GetBool(ProneId);
            if (State != null && !Alive || prone || pelvisBone == null || spineBone == null || neckBone == null) return;
            var right = transform.right;
            // the body built piece by piece keeps its own model's curved back (the hips tipped, the seat out)
            // under the animation: its hips are tucked further and its back stood up more than the ready-made
            // characters' (those are bound straight)
            float tuck = ownBuild ? 20f : 4f;
            pelvisBone.rotation = Quaternion.AngleAxis(-tuck, right) * pelvisBone.rotation;
            if (thighBone != null) thighBone.rotation = Quaternion.AngleAxis(tuck, right) * thighBone.rotation;
            if (thighLeft != null) thighLeft.rotation = Quaternion.AngleAxis(tuck, right) * thighLeft.rotation;
            // how far the back leans forwards (hips to neck), beyond a natural 6 degrees
            var back = neckBone.position - spineBone.position;
            float lean = Mathf.Atan2(Vector3.Dot(back, transform.forward), Vector3.Dot(back, transform.up)) * Mathf.Rad2Deg;
            float straighten = Mathf.Clamp((lean - 6f) * 0.6f, 0f, 14f) + (ownBuild ? 9f : 0f);
            spineBone.rotation = Quaternion.AngleAxis(tuck - straighten, right) * spineBone.rotation;
            // the head held up over the shoulders, not pushed forwards (a little less with the eye at the gun)
            float neck = State != null && State.Aiming ? 5f : 10f;
            neckBone.rotation = Quaternion.AngleAxis(-neck, right) * neckBone.rotation;
        }

        /// <summary>The look is built piece by piece (not a ready-made character of the packs).</summary>
        private bool ownBuild = true;

        /// <summary>
        /// The body hitbox ends just under the head as the animation holds it (standing, crouched, leaning
        /// over the gun): a crouched player's head is a head shot, and a shot passing over it misses.
        /// </summary>
        private void FitBodyHitbox()
        {
            if (proneBox || Head == null || Hitboxes.Length == 0 || !(Hitboxes[0].GetComponent<CapsuleCollider>() is CapsuleCollider body)) return;
            var head = transform.InverseTransformPoint(Head.position);
            float top = Mathf.Clamp(head.y - 0.1f, 0.7f, 1.5f);
            body.height = top;
            body.center = new Vector3(head.x * 0.5f, top / 2f, head.z * 0.5f);
        }

        /// <summary>
        /// 1 while the gun is up at the shoulder (aiming, or shot within the last second), 0 when it is
        /// carried low in the right hand and the arms swing with the steps (as in Battle of Agents).
        /// </summary>
        public float Ready { get; private set; } = 1f;
        public bool Firing => Time.time - lastFire < 0.8f;
        private float lastFire = -10f;

        /// <summary>Low carry: the right hand turns the barrel forwards and down, along the body.</summary>
        private void CarryArms()
        {
            if (State == null || !Alive || weapon < 0 || handBone == null || weapon >= Muzzles.Length || Muzzles[weapon] == null) return;
            bool up = State.Aiming || Time.time - lastFire < 1.1f || State.Prone || (clipThrow && Time.time - throwStart < 0.8f) || (clipSwap && Time.time - swapStart < 0.55f);
            Ready = Mathf.MoveTowards(Ready, up ? 1f : 0f, Time.deltaTime * (up ? 7f : 2.5f));
            if (Anim != null && Anim.layerCount > 1) Anim.SetLayerWeight(1, State.Prone ? 0f : Ready);
            if (Ready > 0.99f) return;
            var muzzle = Muzzles[weapon];
            var want = Quaternion.AngleAxis(48f, transform.right) * transform.forward;
            // a rifle carried as the running clips hold it: the barrel laid through the left hand (it holds the
            // fore-end, not the air); a pistol (or a left hand not out in front) points forwards and down
            if (leftHandBone != null && Weapons.Get(weapon).Primary)
            {
                var toLeft = leftHandBone.position - handBone.position;
                if (toLeft.magnitude > 0.12f && toLeft.magnitude < 0.7f && Vector3.Dot(toLeft.normalized, transform.forward) > 0.25f)
                    want = (toLeft.normalized + transform.up * 0.04f).normalized;
            }
            var turn = Limit(Quaternion.FromToRotation(muzzle.forward, want), 100f);
            handBone.rotation = Quaternion.Slerp(Quaternion.identity, turn, 1f - Ready) * handBone.rotation;
        }

        /// <summary>Grenade throw: the right arm winds up behind the head, swings over and follows through.</summary>
        public void PlayThrow()
        {
            throwStart = Time.time;
            // the animated throw (the arms' layer), standing or crouched; lying down the arm is turned by hand
            clipThrow = Anim != null && Anim.layerCount > 1 && Anim.HasState(1, ThrowStateId) && (State == null || !State.Prone);
            if (clipThrow) Anim.SetTrigger(ThrowId);
        }

        private bool clipThrow;
        private bool clipSwap;
        private static readonly int SwapId = Animator.StringToHash("Swap");
        private static readonly int SwapStateId = Animator.StringToHash("Arms.SwapToPistol");
        private static readonly int ThrowId = Animator.StringToHash("Throw");
        private static readonly int ThrowStateId = Animator.StringToHash("Arms.Throw");

        private void ThrowArm()
        {
            const float length = 0.65f;
            float t = Time.time - throwStart;
            if (t < 0f || t > length || upperArmBone == null || State == null || !Alive || clipThrow) return;
            float angle = t < 0.25f ? Mathf.SmoothStep(0f, -150f, t / 0.25f)
                : t < 0.4f ? Mathf.Lerp(-150f, 40f, (t - 0.25f) / 0.15f)
                : Mathf.SmoothStep(40f, 0f, (t - 0.4f) / (length - 0.4f));
            var right = transform.right;
            // the body turns into the throw: away while winding up, towards the target on release
            if (chestBone != null && !State.Prone) chestBone.rotation = Quaternion.AngleAxis(angle / 150f * 28f, Vector3.up) * chestBone.rotation;
            upperArmBone.rotation = Quaternion.AngleAxis(angle, right) * upperArmBone.rotation;
            if (lowerArmBone != null) lowerArmBone.rotation = Quaternion.AngleAxis(Mathf.Min(0f, angle) * 0.35f, right) * lowerArmBone.rotation;
        }

        private void AimArms()
        {
            if (State == null || !Alive || weapon < 0 || handBone == null || weapon >= Muzzles.Length || Muzzles[weapon] == null) return;
            if (State.MoveY > 1.2f) return;   // sprinting: the gun is carried, not aimed
            if (clipThrow && Time.time - throwStart < 0.75f) return;   // throwing: the clip moves the arm
            if (clipSwap && Time.time - swapStart < 0.45f) return;     // changing weapon: so does the swap's clip
            if (Ready < 0.5f) return;   // carried low
            var muzzle = Muzzles[weapon];
            var target = AimedAt();
            if (chestBone != null && !State.Prone)
            {
                var turn = Quaternion.FromToRotation(muzzle.forward, (target - muzzle.position).normalized);
                chestBone.rotation = Limit(Quaternion.Slerp(Quaternion.identity, turn, 0.75f), 30f) * chestBone.rotation;
            }
            for (int i = 0; i < 2; i++)
                handBone.rotation = Limit(Quaternion.FromToRotation(muzzle.forward, (target - muzzle.position).normalized), 20f) * handBone.rotation;
        }

        /// <summary>The point the gun is held on.</summary>
        private Vector3 AimedAt()
        {
            var forward = Quaternion.Euler(-State.Pitch, State.Yaw, 0) * Vector3.forward;
            // a point right in front of the face (a wall, an obstacle while running) would twist the
            // arms: then aim along the view direction instead
            if (AimPoint.HasValue)
            {
                var toPoint = AimPoint.Value - Eye;
                if (toPoint.magnitude > 4f && Vector3.Dot(toPoint.normalized, forward) > 0.9f) return AimPoint.Value;
            }
            return Eye + forward * 60f;
        }

        private static Quaternion Limit(Quaternion q, float maxDegrees)
        {
            q.ToAngleAxis(out float angle, out var axis);
            if (angle > 180f) angle -= 360f;
            return Mathf.Abs(angle) <= maxDegrees || float.IsNaN(axis.x) ? q : Quaternion.AngleAxis(Mathf.Sign(angle) * maxDegrees, axis);
        }

        public void Init(PlayerState state, bool local, bool bot, Color teamColor)
        {
            State = state;
            Id = state.Id;
            IsLocal = local;
            spawnSeq = state.SpawnSeq;
            foreach (var box in Hitboxes) box.Owner = this;
            SetTeamColor(teamColor);
            Controller.enabled = local || bot;
            if (local)
            {
                gameObject.AddComponent<LocalPlayer>();
                CameraRig.I.Target = this;
                CameraRig.I.Yaw = state.Yaw;
                CameraRig.I.Pitch = 0;
            }
            else if (bot)
            {
                gameObject.AddComponent<Bot>();
            }
            SetWeapon(state.Weapon);
            Alive = state.Alive;
            // the body and the weapons on the agent layer (not the hitboxes): the street lamps of the
            // maps light only that layer, so a player walking up to a lamp is lit by it
            foreach (var r in GetComponentsInChildren<Renderer>(true))
                if (r.GetComponent<Collider>() == null) r.gameObject.layer = World.AgentLayer;
        }

        /// <summary>Called by World every frame with the latest state.</summary>
        public void Sync(PlayerState state, Session s)
        {
            State = state;
            bool driven = IsLocal || (state.IsBot && s.IsHost);
            if (state.SpawnSeq != spawnSeq)
            {
                spawnSeq = state.SpawnSeq;
                Rise();
                Teleport(state.Pos, state.Yaw);
                if (IsLocal) GetComponent<LocalPlayer>()?.OnRespawn();
                if (driven && !IsLocal) GetComponent<Bot>()?.OnRespawn();
            }
            if (!driven)
            {
                // smooth towards the network position
                float k = 1f - Mathf.Exp(-14f * Time.deltaTime);
                var target = state.Pos;
                if ((target - transform.position).sqrMagnitude > 25f) transform.position = target;
                else transform.position = Vector3.Lerp(transform.position, target, k);
                transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.Euler(0, state.Yaw, 0), k);
            }
            Voice(state);
            if (state.Alive != Alive)
            {
                Alive = state.Alive;
                if (Alive) Rise();
                foreach (var box in Hitboxes) box.gameObject.SetActive(Alive);
                if (!Alive && Controller.enabled) Controller.enabled = false;
                if (Alive && driven) Controller.enabled = true;
            }
            if (weapon != state.Weapon) SetWeapon(state.Weapon);
            Animate(state);
        }

        public void Teleport(Vector3 pos, float yaw)
        {
            bool cc = Controller.enabled;
            Controller.enabled = false;
            transform.SetPositionAndRotation(pos, Quaternion.Euler(0, yaw, 0));
            Controller.enabled = cc;
        }

        /// <summary>Tint only the materials named "Team..." (vest, helmet), not the suit, skin or weapons.</summary>
        public void SetTeamColor(Color teamColor)
        {
            foreach (var r in TeamRenderers)
            {
                var materials = r.sharedMaterials;
                for (int i = 0; i < materials.Length; i++)
                {
                    if (materials[i] == null || !materials[i].name.StartsWith("Team")) continue;
                    var block = new MaterialPropertyBlock();
                    block.SetColor("_Color", materials[i].color * teamColor * 1.6f);
                    r.SetPropertyBlock(block, i);
                }
            }
        }

        /// <summary>Dress the agent as the look says (see Wardrobe).</summary>
        public void SetLook(int look)
        {
            // a ready-made character of the pack (when this body has it) in place of the body and its clothes
            int character = Wardrobe.Get(look, Wardrobe.Slot.Character);
            bool ready = false;
            foreach (var p in Parts)
                ready |= character > 0 && p.Object != null && p.Slot == Wardrobe.Slot.Character && ((p.Mask >> character) & 1) == 1;
            ownBuild = !ready;
            foreach (var go in BaseBody)
                if (go != null) go.SetActive(!ready);
            foreach (var part in Parts)
            {
                if (part.Object == null) continue;
                bool on = ((part.Mask >> Wardrobe.Get(look, part.Slot)) & 1) == 1
                          && (!part.HasSecond || ((part.Mask2 >> Wardrobe.Get(look, part.Slot2)) & 1) == 1)
                          && (part.Slot == Wardrobe.Slot.Character ? ready : !ready);
                part.Object.SetActive(on);
                if (!on || !part.Coloured) continue;
                int c = Wardrobe.Get(look, part.ColorSlot);
                foreach (var r in part.Object.GetComponentsInChildren<Renderer>(true))
                {
                    if (part.Materials.Length > 0) r.sharedMaterial = part.Materials[c % part.Materials.Length];
                    else if (part.Colors.Length > 0)
                    {
                        var block = new MaterialPropertyBlock();
                        block.SetColor("_Color", part.Colors[c % part.Colors.Length]);
                        r.SetPropertyBlock(block);
                    }
                }
            }
            if (Skins.Length > 0)
            {
                var tone = Skins[Wardrobe.Get(look, Wardrobe.Slot.Body) % Skins.Length];
                foreach (var r in SkinRenderers)
                {
                    if (r == null) continue;
                    var materials = r.sharedMaterials;
                    for (int i = 0; i < materials.Length; i++)
                        if (materials[i] != null && materials[i].name.StartsWith("Skin_")) materials[i] = tone;
                    r.sharedMaterials = materials;
                }
            }
            CharacterShader.Apply(gameObject);
        }

        public void SetWeapon(int id)
        {
            id = Mathf.Clamp(id, 0, Weapons.Count - 1);
            // a change of weapon while alive: the hand goes to the back (or the hip) and comes up with the other
            if (id != weapon && weapon >= 0 && State != null && Alive && Time.time - swapStart > 0.3f)
            {
                swapStart = Time.time;
                clipSwap = Anim != null && Anim.layerCount > 1 && Anim.HasState(1, SwapStateId) && !State.Prone;
                if (clipSwap) Anim.SetTrigger(SwapId);
            }
            weapon = id;
            bool inHand = visible && Time.time - swapStart > 0.22f && ragdoll == null;
            for (int i = 0; i < WeaponModels.Length; i++)
                if (WeaponModels[i] != null) WeaponModels[i].SetActive(i == weapon && inHand);
            CarryOther();
        }

        /// <summary>The weapon not in the hand, carried on the body: rifles across the back, pistols at the right hip.</summary>
        private void CarryOther()
        {
            int other = State == null ? -1 : weapon == State.Primary ? State.Secondary : weapon == State.Secondary ? State.Primary : -1;
            if (other == weapon) other = -1;
            if (other != backId)
            {
                if (backCopy != null) Destroy(backCopy);
                backCopy = null;
                backId = other;
                if (other >= 0 && other < WeaponModels.Length && WeaponModels[other] != null && other < Muzzles.Length && Muzzles[other] != null) backCopy = MakeCarried(other);
            }
            if (backCopy != null) backCopy.SetActive(visible);
        }

        private GameObject MakeCarried(int id)
        {
            var src = WeaponModels[id];
            bool pistol = !Weapons.Get(id).Primary;
            var bone = pistol ? (thighBone != null ? thighBone : transform) : (chestBone != null ? chestBone : transform);
            bool was = src.activeSelf;
            src.SetActive(true);
            var copy = Instantiate(src, src.transform.position, src.transform.rotation, src.transform.parent);
            src.SetActive(was);
            copy.name = "Carried_" + id;
            // only the look of it: no scripts, flashes, sounds or colliders
            foreach (var c in copy.GetComponentsInChildren<Component>(true))
                if (c != null && !(c is Transform || c is MeshFilter || c is MeshRenderer)) Destroy(c);
            foreach (var r in copy.GetComponentsInChildren<Renderer>(true))
            {
                r.gameObject.layer = World.AgentLayer;
                if (r.name.ToLowerInvariant().Contains("flash")) r.enabled = false;
            }
            // which way its barrel points and where its middle is, in the gun's own space
            var muzzleDir = src.transform.InverseTransformDirection(Muzzles[id].forward);
            var bounds = new Bounds(Muzzles[id].position, Vector3.zero);
            foreach (var r in src.GetComponentsInChildren<MeshRenderer>(true)) bounds.Encapsulate(r.bounds);
            var middle = src.transform.InverseTransformPoint(bounds.center);
            var gunUp = Vector3.ProjectOnPlane(Vector3.up, muzzleDir).normalized;
            var fromGun = Quaternion.Inverse(Quaternion.LookRotation(muzzleDir, gunUp));
            Quaternion want;
            Vector3 at;
            // the body's own frame as it stands, carried along by the bone in any pose
            var frame = bone == chestBone ? chestBone.rotation * chestToRoot : bone == thighBone ? thighBone.rotation * thighToRoot : transform.rotation;
            Vector3 up = frame * Vector3.up, right = frame * Vector3.right, forward = frame * Vector3.forward;
            if (pistol)
            {
                // muzzle down along the thigh, the grip up and back
                want = Quaternion.LookRotation(-up, forward) * fromGun;
                at = bone == thighBone ? thighBone.TransformPoint(hipPoint) : transform.position + up * 0.92f + right * 0.2f - forward * 0.02f;
            }
            else
            {
                // slung across the back: the barrel up over the left shoulder, the top of the gun outwards
                var dir = (up * 0.72f - right * 0.69f).normalized;
                want = Quaternion.LookRotation(dir, -forward) * fromGun;
                at = bone == chestBone ? chestBone.TransformPoint(backPoint) : transform.position + up * 1.3f - forward * 0.24f;
            }
            copy.transform.SetParent(bone, true);
            copy.transform.rotation = want;
            copy.transform.position += at - copy.transform.TransformPoint(middle);
            return copy;
        }

        /// <summary>Weapon change: the right hand goes back over the shoulder (or down to the hip), then forward with the other gun.</summary>
        private void SwapArm()
        {
            const float length = 0.5f;
            float t = Time.time - swapStart;
            if (t < 0f || t > length + 0.05f || upperArmBone == null || State == null || !Alive) return;
            // the gun in the hand appears halfway, when the hand comes back up
            if (weapon >= 0 && weapon < WeaponModels.Length && WeaponModels[weapon] != null && WeaponModels[weapon].activeSelf != (visible && t > 0.22f))
                WeaponModels[weapon].SetActive(visible && t > 0.22f);
            if (t > length || clipSwap) return;   // the clip moves the arm (the arms' layer)
            bool pistol = !Weapons.Get(weapon).Primary;
            float reach = pistol ? 55f : -125f;   // down to the hip / back over the shoulder
            float angle = t < 0.22f ? Mathf.SmoothStep(0f, reach, t / 0.22f) : Mathf.SmoothStep(reach, 0f, (t - 0.22f) / (length - 0.22f));
            upperArmBone.rotation = Quaternion.AngleAxis(angle, transform.right) * upperArmBone.rotation;
            if (lowerArmBone != null) lowerArmBone.rotation = Quaternion.AngleAxis(Mathf.Abs(angle) * -0.4f, transform.right) * lowerArmBone.rotation;
        }

        public void SetVisible(bool value)
        {
            if (visible == value) return;
            visible = value;
            foreach (var r in AllRenderers)
                if (r != null) r.enabled = value;
            SetWeapon(weapon);
        }

        private void Animate(PlayerState s)
        {
            if (Anim == null) return;
            float k = 1f - Mathf.Exp(-10f * Time.deltaTime);
            animMoveX = Mathf.Lerp(animMoveX, s.MoveX, k);
            animMoveY = Mathf.Lerp(animMoveY, s.MoveY, k);
            Anim.SetFloat(MoveXId, animMoveX);
            Anim.SetFloat(MoveYId, animMoveY);
            // shorter, quicker steps when running (same speed over the ground)
            float move = new Vector2(animMoveX, Mathf.Min(1f, animMoveY)).magnitude;
            // smaller, quicker steps for the same speed over the ground: the clips played faster (a short stride
            // walking, shorter still as the run picks up, the sprint a little longer)
            Anim.SetFloat(CadenceId, s.Crouch || s.Prone ? 1f : animMoveY > 1.2f ? 1.2f : 1.12f + 0.2f * Mathf.Clamp01((move - 0.55f) / 0.45f));
            Steps(s, move);
            Anim.SetBool(CrouchId, s.Crouch);
            Anim.SetBool(ProneId, s.Prone);
            if (s.Prone != proneBox && Hitboxes.Length > 0 && Hitboxes[0].GetComponent<CapsuleCollider>() is CapsuleCollider body)
            {
                // body hitbox lies flat while prone
                proneBox = s.Prone;
                body.direction = proneBox ? 2 : 1;
                body.center = proneBox ? new Vector3(0, 0.25f, 0.1f) : new Vector3(0, 0.74f, 0);
                body.height = proneBox ? 1.6f : 1.48f;
                body.radius = proneBox ? 0.25f : 0.3f;
            }
            Anim.SetBool(GroundedId, s.Grounded);
            Anim.SetBool(DeadId, !s.Alive);
            Anim.SetFloat(PitchId, Mathf.Clamp(s.Pitch / 70f, -1f, 1f));
            // how the arms hold the gun: a pistol, a rifle, or the PKM low at the hip
            if (weapon >= 0) Anim.SetInteger(HoldId, Holding(weapon));
            if (Anim.layerCount > 1 && (!s.Alive || s.Prone)) Anim.SetLayerWeight(1, 0f);
        }

        /// <summary>Footsteps (walking, running, sprinting, crouching) and the rustle of crawling.</summary>
        private void Steps(PlayerState s, float move)
        {
            if (!s.Alive || !s.Grounded || move < 0.25f) { stepTimer = Mathf.Min(stepTimer, 0.06f); return; }
            stepTimer -= Time.deltaTime;
            if (stepTimer > 0f) return;
            bool sprint = animMoveY > 1.2f;
            stepTimer = s.Prone ? 0.8f : s.Crouch ? 0.45f : sprint ? 0.22f : move < 0.6f ? 0.38f : 0.25f;   // in step with the quicker strides
            bool running = !s.Crouch && (sprint || move > 0.8f);
            // the same loudness for everyone: Sfx.Step lowers the others' steps with their distance
            float volume = 0.42f * (s.Crouch ? 0.45f : 1f) * (sprint ? 1.15f : 1f);
            // recorded steps (Fantozzi, CC0): soft ground in the village, stone and concrete elsewhere;
            // the made-up ones only when the recordings are missing
            // the player's own footstep recording first, then the recorded ones by ground
            string surface = Sfx.Count("step_b2_") > 0 ? "step_b2_"
                : World.I != null && World.I.Layout != null && World.I.Layout.Name == "VILLAGE" ? "fs_sand_" : "fs_stone_";
            int recorded = Sfx.Count(surface);
            string clip = s.Prone ? "crawl_" + (stepIndex++ % 2)
                : recorded > 0 ? surface + (stepIndex++ % recorded)
                : running ? "step_run_" + (stepIndex++ % 3)
                : "step_" + (stepIndex++ % 4);
            if (recorded > 0 && !s.Prone) volume *= running ? 0.9f : 0.75f;
            Sfx.Step(clip, transform.position, s.Prone ? volume * 0.8f : volume, IsLocal);
        }

        private float lastHealth = 100f, nextPain;

        /// <summary>A cry when hit and when killed (Michel Baradari, CC-BY 3.0), heard around the body.</summary>
        private void Voice(PlayerState s)
        {
            if (s.Alive && s.Health < lastHealth - 0.5f && Time.time >= nextPain && Sfx.Count("pain_") > 0)
            {
                nextPain = Time.time + 0.6f;
                Sfx.PlayAt("pain_" + Random.Range(0, Sfx.Count("pain_")), Chest, IsLocal ? 0.55f : 0.8f, 1f);
            }
            if (!s.Alive && Alive && Sfx.Count("death_") > 0)
                Sfx.PlayAt("death_" + Random.Range(0, Sfx.Count("death_")), Chest, 0.9f, 1f);
            lastHealth = s.Health;
        }

        public void PlayFire()
        {
            lastFire = Time.time;
            kickSpeed = Mathf.Min(kickSpeed + 24f, 40f);
            if (Anim != null) Anim.SetTrigger(FireId);
        }
        public void PlayReload()
        {
            reloadUntil = Time.time + 2.3f;   // the clip has both hands for that long
            if (Anim != null) Anim.SetTrigger(ReloadId);
        }

        private GameObject syringe;
        private float syringeUntil;
        private static Material barrelMat, plungerMat, needleMat;
        private static readonly Material[] liquidMats = new Material[2];

        /// <summary>
        /// A syringe in the right hand for a moment: green adrenaline (kind 0) or dark red blood given to a
        /// team mate (kind 1). Built from a few small cylinders, no model file.
        /// </summary>
        public void ShowSyringe(byte kind, float seconds)
        {
            if (syringe != null) Destroy(syringe);
            Material M(ref Material m, Color c, float smooth, float metal)
            {
                if (m == null) { m = new Material(Shader.Find("UA/Surface")) { color = c }; m.SetFloat("_Glossiness", smooth); m.SetFloat("_Metallic", metal); }
                return m;
            }
            barrelMat = M(ref barrelMat, new Color(0.86f, 0.9f, 0.92f), 0.85f, 0f);
            plungerMat = M(ref plungerMat, new Color(0.15f, 0.35f, 0.75f), 0.4f, 0f);
            needleMat = M(ref needleMat, new Color(0.8f, 0.8f, 0.82f), 0.9f, 1f);
            liquidMats[kind & 1] = M(ref liquidMats[kind & 1], kind == 0 ? new Color(0.35f, 0.95f, 0.45f) : new Color(0.5f, 0.02f, 0.03f), 0.9f, 0f);
            syringe = new GameObject("Syringe");
            void Part(Vector3 local, float radius, float length, Material m)
            {
                var c = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                Destroy(c.GetComponent<Collider>());
                c.transform.SetParent(syringe.transform, false);
                c.transform.localPosition = local;
                c.transform.localRotation = Quaternion.Euler(90, 0, 0);   // along +Z
                c.transform.localScale = new Vector3(radius * 2f, length / 2f, radius * 2f);
                var r = c.GetComponent<Renderer>();
                r.sharedMaterial = m;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            Part(new Vector3(0, 0, 0), 0.016f, 0.11f, barrelMat);
            Part(new Vector3(0, 0, 0.012f), 0.012f, 0.07f, liquidMats[kind & 1]);
            Part(new Vector3(0, 0, -0.075f), 0.005f, 0.05f, plungerMat);
            Part(new Vector3(0, 0, -0.1f), 0.02f, 0.008f, plungerMat);
            Part(new Vector3(0, 0, 0.075f), 0.0015f, 0.04f, needleMat);
            syringeUntil = Time.time + seconds;
        }

        private void HoldSyringe()
        {
            if (syringe == null) return;
            if (Time.time > syringeUntil || !Alive) { Destroy(syringe); syringe = null; return; }
            // held in the right hand, the needle forward and a little down
            var hand = handBone != null ? handBone.position : transform.position + transform.up * 1.2f + transform.right * 0.25f;
            syringe.transform.SetPositionAndRotation(hand + transform.forward * 0.05f, Quaternion.LookRotation(transform.forward * 0.8f - transform.up * 0.5f + transform.right * 0.2f));
        }
    }
}
