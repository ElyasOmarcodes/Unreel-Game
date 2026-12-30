using System.Collections.Generic;
using UnityEngine;

namespace UA
{
    /// <summary>
    /// A dead body falling by its own weight: for the time it lies there its bones are twelve weights joined as a
    /// body is (knees and elbows bend one way, a spine a little, shoulders all round). The joints are made with the
    /// body standing straight, as it was modelled, then it is put back as it was hit: so they know how far they go.
    /// </summary>
    public class Ragdoll : MonoBehaviour
    {
        public const int BodyLayer = 14;
        private static int falling;
        private static bool layersSet;

        /// <summary>Only so many bodies fall this way at once, and none on the weakest phones (those play the clip).</summary>
        public static bool Room => falling < 6 && Settings.Quality > 0;

        private class Part
        {
            public string Name;
            public Transform Bone;
            public Rigidbody Body;
            public Collider Shape;
            public CharacterJoint Joint;
            public int Layer;
        }

        // the weights: bone, the one it hangs on, the bone at its other end, thickness, kilograms
        private static readonly (string bone, string on, string end, float thick, float kilos)[] Plan =
        {
            ("pelvis", null, null, 0.125f, 12f), ("spine_01", "pelvis", null, 0.125f, 9f), ("spine_03", "spine_01", null, 0.14f, 14f), ("neck_01", "spine_03", null, 0.105f, 5f),
            ("thigh_l", "pelvis", "calf_l", 0.075f, 8f), ("calf_l", "thigh_l", "foot_l", 0.055f, 4.5f), ("thigh_r", "pelvis", "calf_r", 0.075f, 8f), ("calf_r", "thigh_r", "foot_r", 0.055f, 4.5f),
            ("upperarm_l", "spine_03", "lowerarm_l", 0.048f, 2.6f), ("lowerarm_l", "upperarm_l", "hand_l", 0.042f, 2f), ("upperarm_r", "spine_03", "lowerarm_r", 0.048f, 2.6f), ("lowerarm_r", "upperarm_r", "hand_r", 0.042f, 2f),
        };

        private readonly List<Part> parts = new List<Part>();
        private Transform[] all;
        private Vector3[] places;
        private Quaternion[] turns;
        private Animator animator;
        private GameObject gun;
        private float start;
        private bool still, ended;
        private static PhysicsMaterial flesh;

        /// <summary>Makes the body fall from the pose it has now, going on at 'speed'; null if it has not the bones for it.</summary>
        public static Ragdoll Drop(Agent agent, Transform model, Vector3 speed)
        {
            if (agent.RestBones.Length == 0 || agent.RestBones.Length != agent.RestTurns.Length) return null;
            if (!layersSet)
            {
                layersSet = true;
                for (int i = 0; i < 32; i++) Physics.IgnoreLayerCollision(BodyLayer, i, i != 0 && i != World.FenceLayer);
            }
            var r = agent.gameObject.AddComponent<Ragdoll>();
            if (r.Make(agent, model, speed)) return r;
            r.End();
            return null;
        }

        private bool Make(Agent agent, Transform model, Vector3 speed)
        {
            falling++;
            start = Time.time;
            animator = agent.Anim;
            all = model.GetComponentsInChildren<Transform>(true);
            places = new Vector3[all.Length];
            turns = new Quaternion[all.Length];
            var byName = new Dictionary<string, Transform>();
            for (int i = 0; i < all.Length; i++)
            {
                places[i] = all[i].localPosition;
                turns[i] = all[i].localRotation;
                string n = all[i].name.ToLowerInvariant();
                if (!byName.ContainsKey(n)) byName[n] = all[i];
            }
            foreach (var p in Plan)
                if (!byName.ContainsKey(p.bone) || p.end != null && !byName.ContainsKey(p.end)) return false;

            // every bone as it stands when the body stands straight
            var rest = new Dictionary<Transform, Quaternion>();
            for (int i = 0; i < agent.RestBones.Length; i++)
                if (agent.RestBones[i] != null) rest[agent.RestBones[i]] = agent.transform.rotation * agent.RestTurns[i];
            Vector3 up = Vector3.up, forward = agent.transform.rotation * agent.RestFacing;
            var right = Vector3.Cross(up, forward).normalized;

            // straightened (parents first), the arms half lowered and forwards: the middle of what a shoulder can do
            var bend = new Dictionary<string, Vector3>();
            foreach (var p in Plan)
            {
                if (!rest.TryGetValue(byName[p.bone], out var straight)) { Put(); return false; }
                byName[p.bone].rotation = straight;
            }
            foreach (string s in new[] { "_l", "_r" })
            {
                Transform upper = byName["upperarm" + s], lower = byName["lowerarm" + s];
                var along = (lower.position - upper.position).normalized;
                float side = Mathf.Sign(Vector3.Dot(along, right));
                var turn = Quaternion.FromToRotation(along, (right * (side * 0.5f) - up * 0.6f + forward * 0.62f).normalized);
                bend["lowerarm" + s] = turn * Vector3.Cross(along, forward).normalized;   // the forearm comes forwards
                upper.rotation = turn * upper.rotation;
                bend["upperarm" + s] = (lower.position - upper.position).normalized;
            }

            if (flesh == null) flesh = new PhysicsMaterial("Body") { dynamicFriction = 0.75f, staticFriction = 0.85f, bounciness = 0f, frictionCombine = PhysicsMaterialCombine.Average };
            var made = new Dictionary<string, Part>();
            foreach (var p in Plan)
            {
                var bone = byName[p.bone];
                var part = new Part { Name = p.bone, Bone = bone, Layer = bone.gameObject.layer };
                bone.gameObject.layer = BodyLayer;
                part.Shape = Shape(bone, p.end != null ? byName[p.end] : null, p.bone, p.thick, right, up);
                part.Shape.sharedMaterial = flesh;
                var body = part.Body = bone.gameObject.AddComponent<Rigidbody>();
                body.mass = p.kilos;
                body.linearDamping = 0.05f;
                body.angularDamping = 0.9f;
                body.maxDepenetrationVelocity = 2.5f;
                body.solverIterations = 12;
                body.interpolation = RigidbodyInterpolation.Interpolate;
                made[p.bone] = part;
                parts.Add(part);
                if (p.on == null) continue;
                var j = part.Joint = bone.gameObject.AddComponent<CharacterJoint>();
                // (a joint's angle runs against Unity's own turns: a knee, which turns forwards about the right, is below zero)
                if (p.bone.StartsWith("spine_01")) Set(j, bone, right, forward, -38f, 14f, 16f, 14f);
                else if (p.bone.StartsWith("spine")) Set(j, bone, right, forward, -24f, 10f, 13f, 12f);
                else if (p.bone.StartsWith("neck")) Set(j, bone, right, forward, -38f, 28f, 28f, 35f);
                else if (p.bone.StartsWith("thigh")) Set(j, bone, right, forward, -18f, 95f, 30f, 22f);
                else if (p.bone.StartsWith("calf")) Set(j, bone, right, forward, -128f, 2f, 4f, 4f);
                else if (p.bone.StartsWith("upperarm")) Set(j, bone, bend[p.bone], Vector3.Cross(bend[p.bone], up).normalized, -45f, 45f, 76f, 76f);
                else Set(j, bone, bend[p.bone], Vector3.Cross(bend[p.bone], bend[p.bone.Replace("lower", "upper")]).normalized, -132f, 2f, 6f, 6f);
                j.connectedBody = made[p.on].Body;
                j.enableProjection = true;
                j.projectionDistance = 0.06f;
                j.projectionAngle = 25f;
                j.enablePreprocessing = false;
            }

            // back as it was when it was hit
            Put();
            if (animator != null) animator.enabled = false;
            foreach (var p in parts) p.Body.linearVelocity = speed;
            return true;
        }

        /// <summary>Every bone as it was when the body was hit.</summary>
        private void Put()
        {
            for (int i = 0; all != null && i < all.Length; i++)
            {
                if (all[i] == null) continue;
                all[i].localPosition = places[i];
                all[i].localRotation = turns[i];
            }
        }

        private static void Set(CharacterJoint j, Transform bone, Vector3 axis, Vector3 swing, float low, float high, float swing1, float swing2)
        {
            j.axis = bone.InverseTransformDirection(axis);
            j.swingAxis = bone.InverseTransformDirection(swing);
            j.anchor = Vector3.zero;
            j.lowTwistLimit = new SoftJointLimit { limit = low };
            j.highTwistLimit = new SoftJointLimit { limit = high };
            j.swing1Limit = new SoftJointLimit { limit = swing1 };
            j.swing2Limit = new SoftJointLimit { limit = swing2 };
        }

        /// <summary>The round shape of a limb from its bone to the next, or of a piece of the trunk, lying across it.</summary>
        private static Collider Shape(Transform bone, Transform end, string name, float thick, Vector3 right, Vector3 up)
        {
            float scale = Mathf.Max(1e-5f, Mathf.Abs(bone.lossyScale.x));
            if (name == "neck_01")
            {
                var ball = bone.gameObject.AddComponent<SphereCollider>();
                ball.center = bone.InverseTransformPoint(bone.position + up * 0.17f);
                ball.radius = thick / scale;
                return ball;
            }
            Vector3 from, to;
            if (end != null)
            {
                from = bone.position;
                var way = (end.position - from).normalized;
                to = end.position + way * (name.StartsWith("calf") ? 0.08f : name.StartsWith("lowerarm") ? 0.14f : 0f);
            }
            else
            {
                float wide = name == "pelvis" ? 0.17f : name == "spine_01" ? 0.15f : 0.2f, high = name == "pelvis" ? 0f : name == "spine_01" ? 0.08f : 0.09f;
                from = bone.position + up * high - right * wide;
                to = bone.position + up * high + right * wide;
            }
            var c = bone.gameObject.AddComponent<CapsuleCollider>();
            var own = bone.InverseTransformDirection((to - from).normalized);
            c.direction = Mathf.Abs(own.x) > Mathf.Abs(own.y) ? Mathf.Abs(own.x) > Mathf.Abs(own.z) ? 0 : 2 : Mathf.Abs(own.y) > Mathf.Abs(own.z) ? 1 : 2;
            c.center = bone.InverseTransformPoint((from + to) / 2f);
            c.radius = thick / scale;
            c.height = (Vector3.Distance(from, to) + (end != null ? thick : 0f)) / scale;
            return c;
        }

        /// <summary>Struck there, that way ('force' 1: a rifle's bullet); a blast throws the whole body.</summary>
        public void Push(Vector3 point, Vector3 way, float force, bool blast)
        {
            if (ended || parts.Count == 0) return;
            if (still) Wake();
            Part hit = null;
            float best = float.MaxValue;
            foreach (var p in parts)
            {
                if (p.Body == null) continue;
                if (blast)
                {
                    p.Body.linearVelocity += (way + Vector3.up * 0.55f) * (3.1f * force);
                    p.Body.angularVelocity += Random.insideUnitSphere * 2.5f * force;
                    continue;
                }
                p.Body.linearVelocity += way * (0.75f * force);
                float d = (p.Body.worldCenterOfMass - point).sqrMagnitude;
                if (d < best) { best = d; hit = p; }
            }
            if (hit != null) hit.Body.AddForceAtPosition(way * Mathf.Min(48f, hit.Body.mass * 4.5f) * force, point, ForceMode.Impulse);
        }

        /// <summary>The gun falls out of the hand: a copy of it, only to be seen.</summary>
        public void LetGo(GameObject held, Vector3 speed)
        {
            gun = Instantiate(held, held.transform.position, held.transform.rotation);
            gun.transform.localScale = held.transform.lossyScale;
            gun.name = "Dropped";
            foreach (var c in gun.GetComponentsInChildren<Component>(true))
                if (c != null && !(c is Transform || c is MeshFilter || c is MeshRenderer)) Destroy(c);
            var box = new Bounds();
            bool any = false;
            foreach (var m in gun.GetComponentsInChildren<MeshFilter>(true))
            {
                if (m.sharedMesh == null || m.name.ToLowerInvariant().Contains("flash")) continue;
                var b = m.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    var p = gun.transform.InverseTransformPoint(m.transform.TransformPoint(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) * 2 - 1, (i & 2) - 1, (i & 4) / 2 - 1))));
                    if (any) box.Encapsulate(p); else { box = new Bounds(p, Vector3.zero); any = true; }
                }
            }
            if (!any) { Destroy(gun); gun = null; return; }
            foreach (var r in gun.GetComponentsInChildren<Renderer>(true)) r.gameObject.layer = World.AgentLayer;
            gun.layer = BodyLayer;
            var c1 = gun.AddComponent<BoxCollider>();
            c1.center = box.center;
            c1.size = Vector3.Max(box.size * 0.9f, Vector3.one * 0.03f);
            c1.sharedMaterial = flesh;
            var body = gun.AddComponent<Rigidbody>();
            body.mass = 4f;
            body.angularDamping = 0.6f;
            body.interpolation = RigidbodyInterpolation.Interpolate;
            body.maxDepenetrationVelocity = 2.5f;
            body.linearVelocity = speed + Vector3.up * 0.8f + Random.insideUnitSphere * 0.7f;
            body.angularVelocity = Random.insideUnitSphere * 4f;
        }

        private void Update()
        {
            if (ended || still || Time.time - start < 2.5f) return;
            float most = 0f;
            foreach (var p in parts) if (p.Body != null) most = Mathf.Max(most, p.Body.linearVelocity.sqrMagnitude);
            // lying still (or long enough): no more work for the physics
            if (most > 0.01f && Time.time - start < 7f) return;
            still = true;
            foreach (var p in parts) if (p.Body != null) p.Body.isKinematic = true;
            if (gun != null && gun.TryGetComponent<Rigidbody>(out var g)) g.isKinematic = true;
        }

        private void Wake()
        {
            still = false;
            start = Time.time;
            foreach (var p in parts) if (p.Body != null) p.Body.isKinematic = false;
        }

        /// <summary>The weights and joints taken off again, the bones as they were, the animation going on.</summary>
        public void End()
        {
            if (ended) return;
            ended = true;
            falling = Mathf.Max(0, falling - 1);
            foreach (var p in parts) if (p.Joint != null) DestroyImmediate(p.Joint);
            foreach (var p in parts)
            {
                if (p.Bone == null) continue;
                p.Bone.gameObject.layer = p.Layer;
                if (p.Body != null) DestroyImmediate(p.Body);
                if (p.Shape != null) DestroyImmediate(p.Shape);
            }
            parts.Clear();
            Put();
            if (animator != null) animator.enabled = true;
            if (gun != null) Destroy(gun);
            Destroy(this);
        }

        private void OnDestroy()
        {
            if (ended) return;
            ended = true;
            falling = Mathf.Max(0, falling - 1);
            if (gun != null) Destroy(gun);
        }
    }
}
