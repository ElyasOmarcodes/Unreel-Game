using System;
using System.Collections;
using System.Collections.Generic;
using System.Threading.Tasks;
using Unity.Collections;
using Unity.Jobs;
using UnityEngine;
using UnityEngine.Rendering;

namespace UA
{
    /// <summary>
    /// On the root of a map scene: its meshes, packed small (MeshCodec; put there by the editor's MeshPacker), unpacked
    /// beside the game while the map is loading. The map's things wait switched off until all of them are there.
    /// </summary>
    public class MeshPack : MonoBehaviour
    {
        public TextAsset Data;
        /// <summary>Where each part begins in the data (and the end of the last), and how many meshes it holds.</summary>
        public int[] Starts = new int[0], Counts = new int[0];
        /// <summary>For every mesh: how many kinds of values a corner has, then three bytes each (what, format, how many).</summary>
        public byte[] Layouts = new byte[0];
        public Bounds[] Extents = new Bounds[0];
        public MeshFilter[] Filters = new MeshFilter[0];
        public int[] FilterMesh = new int[0];
        public MeshCollider[] Colliders = new MeshCollider[0];
        public int[] ColliderMesh = new int[0];
        /// <summary>The map's things, switched on when it is whole.</summary>
        public GameObject[] Waiting = new GameObject[0];

        private Mesh[] meshes = new Mesh[0];

        private struct Bake : IJobParallelFor
        {
            [ReadOnly] public NativeArray<int> Mesh;
            [ReadOnly] public NativeArray<bool> Convex;
            public void Execute(int i) => Physics.BakeMesh(Mesh[i], Convex[i]);
        }

        private class Part
        {
            public List<MeshCodec.Raw> Meshes;
            public List<ushort[]> Small = new List<ushort[]>();   // the triangles of a mesh with few enough corners
        }

        private static Part Read(byte[] data, int start, int length)
        {
            var part = new Part { Meshes = MeshCodec.Read(data, start, length) };
            foreach (var m in part.Meshes)
            {
                ushort[] small = null;
                if (m.Corners <= 65535)
                {
                    small = new ushort[m.Index.Length];
                    for (int i = 0; i < small.Length; i++) small[i] = (ushort)m.Index[i];
                }
                part.Small.Add(small);
            }
            return part;
        }

        public IEnumerator Unpack()
        {
            float began = Time.realtimeSinceStartup;
            meshes = new Mesh[Extents.Length];
            var solid = new HashSet<int>(ColliderMesh);
            var bytes = Data.bytes;
            var tasks = new Task<Part>[Counts.Length];
            const MeshUpdateFlags quick = MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontNotifyMeshUsers | MeshUpdateFlags.DontResetBoneBounds;
            int made = 0, at = 0;
            float frame = Time.realtimeSinceStartup;
            for (int p = 0; p < tasks.Length; p++)
            {
                for (int q = p; q < tasks.Length && q < p + 3; q++)   // a few at a time: little memory
                {
                    if (tasks[q] != null) continue;
                    int start = Starts[q], length = Starts[q + 1] - start;
                    tasks[q] = Task.Run(() => Read(bytes, start, length));
                }
                while (!tasks[p].IsCompleted) { yield return null; frame = Time.realtimeSinceStartup; }
                if (tasks[p].IsFaulted) { Debug.LogError($"[UA] the map's meshes could not be read: {tasks[p].Exception?.GetBaseException()}"); break; }
                var part = tasks[p].Result;
                tasks[p] = null;
                for (int k = 0; k < part.Meshes.Count; k++, made++)
                {
                    var raw = part.Meshes[k];
                    var layout = new VertexAttributeDescriptor[Layouts[at++]];
                    for (int i = 0; i < layout.Length; i++, at += 3)
                        layout[i] = new VertexAttributeDescriptor((VertexAttribute)Layouts[at], (VertexAttributeFormat)Layouts[at + 1], Layouts[at + 2]);
                    var mesh = new Mesh { name = "Packed_" + made };
                    mesh.SetVertexBufferParams(raw.Corners, layout);
                    mesh.SetVertexBufferData(raw.Data, 0, 0, raw.Data.Length, 0, quick);
                    var small = part.Small[k];
                    mesh.SetIndexBufferParams(raw.Index.Length, small != null ? IndexFormat.UInt16 : IndexFormat.UInt32);
                    if (small != null) mesh.SetIndexBufferData(small, 0, 0, small.Length, quick);
                    else mesh.SetIndexBufferData(raw.Index, 0, 0, raw.Index.Length, quick);
                    mesh.subMeshCount = 1;
                    mesh.SetSubMesh(0, new SubMeshDescriptor(0, raw.Index.Length) { bounds = Extents[made], vertexCount = raw.Corners }, quick);
                    mesh.bounds = Extents[made];
                    mesh.UploadMeshData(!solid.Contains(made));   // (a solid one is read once more by the physics)
                    meshes[made] = mesh;
                    if (Time.realtimeSinceStartup - frame > 0.02f) { yield return null; frame = Time.realtimeSinceStartup; }
                }
            }
            Resources.UnloadAsset(Data);
            // the solid ones made ready for the physics, beside the game too
            var ids = new List<int>();
            var convex = new List<bool>();
            var seen = new HashSet<(int, bool)>();
            for (int i = 0; i < Colliders.Length; i++)
                if (Colliders[i] != null && meshes[ColliderMesh[i]] != null && seen.Add((ColliderMesh[i], Colliders[i].convex)))
                {
                    ids.Add(meshes[ColliderMesh[i]].GetInstanceID());
                    convex.Add(Colliders[i].convex);
                }
            baked = new NativeArray<int>(ids.ToArray(), Allocator.Persistent);
            bakedConvex = new NativeArray<bool>(convex.ToArray(), Allocator.Persistent);
            baking = new Bake { Mesh = baked, Convex = bakedConvex }.Schedule(ids.Count, 4);
            JobHandle.ScheduleBatchedJobs();
            while (!baking.IsCompleted) yield return null;
            Finish();
            for (int i = 0; i < Filters.Length; i++) if (Filters[i] != null) Filters[i].sharedMesh = meshes[FilterMesh[i]];
            for (int i = 0; i < Colliders.Length; i++) if (Colliders[i] != null) Colliders[i].sharedMesh = meshes[ColliderMesh[i]];
            foreach (var go in Waiting) if (go != null) go.SetActive(true);
            Debug.Log($"[UA] {made} of {meshes.Length} meshes unpacked from {bytes.Length / 1000} KB in {Time.realtimeSinceStartup - began:0.00} s");
        }

        private NativeArray<int> baked;
        private NativeArray<bool> bakedConvex;
        private JobHandle baking;

        private void Finish()
        {
            if (!baked.IsCreated) return;
            baking.Complete();
            baked.Dispose();
            bakedConvex.Dispose();
        }

        private void OnDestroy()
        {
            Finish();
            foreach (var m in meshes) if (m != null) Destroy(m);   // made here: nobody else throws them away
        }
    }
}
