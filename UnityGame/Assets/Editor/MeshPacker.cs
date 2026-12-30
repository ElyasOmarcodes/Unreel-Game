using System.Collections.Generic;
using System.IO;
using System.Linq;
using UA;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

/// <summary>
/// Takes the meshes made for a finished map out of its scene and writes them into one small file (MeshCodec),
/// read again while the map is loading (MeshPack): about a third of what they take in the APK otherwise.
/// </summary>
public static class MeshPacker
{
    private const int PartBytes = 1500000;
    private const string Folder = "Assets/Generated/Packs";

    public static void Pack(GameObject root, string name)
    {
        var filters = root.GetComponentsInChildren<MeshFilter>(true).Where(f => f.sharedMesh != null).ToArray();
        var colliders = root.GetComponentsInChildren<MeshCollider>(true).Where(c => c.sharedMesh != null).ToArray();
        var number = new Dictionary<Mesh, int>();
        var raws = new List<MeshCodec.Raw>();
        var layouts = new List<byte>();
        var extents = new List<Bounds>();
        long before = 0;
        foreach (var mesh in filters.Select(f => f.sharedMesh).Concat(colliders.Select(c => c.sharedMesh)).Distinct())
        {
            if (!AssetDatabase.GetAssetPath(mesh).StartsWith("Assets/Generated/")) continue;
            var raw = Read(mesh, layouts);
            if (raw == null) continue;
            number[mesh] = raws.Count;
            raws.Add(raw);
            extents.Add(mesh.bounds);
            before += raw.Data.Length + raw.Index.Length * 2;
        }
        if (raws.Count == 0) return;

        var starts = new List<int>();
        var counts = new List<int>();
        var file = new MemoryStream();
        for (int i = 0; i < raws.Count;)
        {
            var part = new List<MeshCodec.Raw>();
            int size = 0;
            while (i < raws.Count && (part.Count == 0 || size + raws[i].Data.Length < PartBytes)) { size += raws[i].Data.Length; part.Add(raws[i++]); }
            var bytes = MeshCodec.Write(part, Stronger);
            // read back at once: a map that would not come up in the game must not be built
            var again = MeshCodec.Read(bytes, 0, bytes.Length);
            if (again.Count != part.Count || Enumerable.Range(0, part.Count).Any(k => again[k].Index.Length != part[k].Index.Length))
                throw new System.Exception($"[Map] {name}: its packed meshes do not read back");
            starts.Add((int)file.Length);
            counts.Add(part.Count);
            file.Write(bytes, 0, bytes.Length);
        }
        starts.Add((int)file.Length);
        AssetSetup.Folder(Folder);
        string path = $"{Folder}/{name}.bytes";
        File.WriteAllBytes(path, file.ToArray());
        AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);

        var pack = root.AddComponent<MeshPack>();
        pack.Data = AssetDatabase.LoadAssetAtPath<TextAsset>(path);
        if (pack.Data == null) throw new System.Exception($"[Map] {name}: no pack at {path}");
        pack.Starts = starts.ToArray();
        pack.Counts = counts.ToArray();
        pack.Layouts = layouts.ToArray();
        pack.Extents = extents.ToArray();
        pack.Filters = filters.Where(f => number.ContainsKey(f.sharedMesh)).ToArray();
        pack.FilterMesh = pack.Filters.Select(f => number[f.sharedMesh]).ToArray();
        pack.Colliders = colliders.Where(c => number.ContainsKey(c.sharedMesh)).ToArray();
        pack.ColliderMesh = pack.Colliders.Select(c => number[c.sharedMesh]).ToArray();
        foreach (var f in pack.Filters) f.sharedMesh = null;
        foreach (var c in pack.Colliders) c.sharedMesh = null;
        // nothing of a half loaded map is seen: its things are switched on when it is whole
        pack.Waiting = Enumerable.Range(0, root.transform.childCount).Select(i => root.transform.GetChild(i).gameObject).Where(g => g.activeSelf).ToArray();
        foreach (var go in pack.Waiting) go.SetActive(false);
        Debug.Log($"[Map] {name}: {raws.Count} meshes ({pack.Filters.Length} shown, {pack.Colliders.Length} solid) packed from {before / 1000} to {file.Length / 1000} KB in {counts.Count} parts");
    }

    /// <summary>A stream packed by the system's xz as bare LZMA (UA.Lzma reads it); null without xz: then it is deflated.</summary>
    private static byte[] Stronger(byte[] stream)
    {
        string plain = Path.GetTempFileName();
        try
        {
            File.WriteAllBytes(plain, stream);
            var start = new System.Diagnostics.ProcessStartInfo("xz", $"--format=raw --lzma1=dict=32MiB,lc=3,lp=0,pb=0,mode=normal,nice=273,mf=bt4,depth=512 -c \"{plain}\"") { RedirectStandardOutput = true, UseShellExecute = false, CreateNoWindow = true };
            using (var xz = System.Diagnostics.Process.Start(start))
            {
                var packed = new MemoryStream();
                xz.StandardOutput.BaseStream.CopyTo(packed);
                xz.WaitForExit();
                return xz.ExitCode == 0 && packed.Length > 5 ? packed.ToArray() : null;
            }
        }
        catch (System.ComponentModel.Win32Exception) { return null; }
        finally { File.Delete(plain); }
    }

    /// <summary>A mesh as the game will have it: the place in full, normals and tangents as they are or as halves, colours in bytes, texture places as halves where these are fine enough.</summary>
    private static MeshCodec.Raw Read(Mesh mesh, List<byte> layouts)
    {
        if (mesh.subMeshCount != 1 || mesh.GetTopology(0) != MeshTopology.Triangles || mesh.vertexCount == 0 || mesh.blendShapeCount > 0) return null;
        using (var all = MeshUtility.AcquireReadOnlyMeshData(mesh))
        {
            var d = all[0];
            int n = d.vertexCount;
            if (d.GetVertexAttributeFormat(VertexAttribute.Position) != VertexAttributeFormat.Float32 || d.GetVertexAttributeDimension(VertexAttribute.Position) != 3) return null;
            if (d.HasVertexAttribute(VertexAttribute.BlendWeight)) return null;
            var streams = Enumerable.Range(0, d.vertexBufferCount).Select(s => d.GetVertexData<byte>(s).ToArray()).ToArray();
            var kinds = new List<(VertexAttribute what, VertexAttributeFormat format, int many, byte[] values)>();
            foreach (VertexAttribute a in new[] { VertexAttribute.Position, VertexAttribute.Normal, VertexAttribute.Tangent, VertexAttribute.Color, VertexAttribute.TexCoord0, VertexAttribute.TexCoord1, VertexAttribute.TexCoord2, VertexAttribute.TexCoord3 })
            {
                if (!d.HasVertexAttribute(a)) continue;
                var format = d.GetVertexAttributeFormat(a);
                int many = d.GetVertexAttributeDimension(a), size = Size(format) * many, stream = d.GetVertexAttributeStream(a), from = d.GetVertexAttributeOffset(a), step = d.GetVertexBufferStride(stream);
                var v = new byte[n * size];
                for (int i = 0; i < n; i++) System.Buffer.BlockCopy(streams[stream], i * step + from, v, i * size, size);
                if (a != VertexAttribute.Position && format == VertexAttributeFormat.Float32)
                {
                    var f = new float[n * many];
                    System.Buffer.BlockCopy(v, 0, f, 0, v.Length);
                    if (a == VertexAttribute.Color)
                    {
                        v = Wide(f, n, many, 1f, x => new[] { (byte)Mathf.RoundToInt(Mathf.Clamp01(x) * 255f) });
                        (format, many) = (VertexAttributeFormat.UNorm8, 4);
                    }
                    else if (a == VertexAttribute.Normal || a == VertexAttribute.Tangent || f.All(x => Mathf.Abs(x) <= 8f))
                    {
                        // directions to a sixteenth of a degree: nothing one could see, and a quarter less to store
                        float fine = a == VertexAttribute.Normal ? 512f : a == VertexAttribute.Tangent ? 128f : 0f;
                        v = Wide(f, n, many, 0f, x => System.BitConverter.GetBytes(Mathf.FloatToHalf(fine > 0f ? Mathf.Round(x * fine) / fine : x)));
                        (format, many) = (VertexAttributeFormat.Float16, many <= 2 ? 2 : 4);
                    }
                    else   // far from nought: a half would be too coarse there; rounded a little, it packs well
                    {
                        for (int i = 0; i < f.Length; i++) f[i] = Mathf.Round(f[i] * 4096f) / 4096f;
                        System.Buffer.BlockCopy(f, 0, v, 0, v.Length);
                    }
                }
                if (Size(format) * many % 4 != 0) return null;
                kinds.Add((a, format, many, v));
            }
            var raw = new MeshCodec.Raw { Corners = n, Stride = kinds.Sum(k => k.values.Length / n) };
            raw.Data = new byte[n * raw.Stride];
            int at = 0;
            foreach (var k in kinds)
            {
                int size = k.values.Length / n;
                for (int i = 0; i < n; i++) System.Buffer.BlockCopy(k.values, i * size, raw.Data, i * raw.Stride + at, size);
                at += size;
            }
            var sub = d.GetSubMesh(0);
            raw.Index = d.indexFormat == IndexFormat.UInt16
                ? d.GetIndexData<ushort>().ToArray().Skip(sub.indexStart).Take(sub.indexCount).Select(i => i + sub.baseVertex).ToArray()
                : d.GetIndexData<uint>().ToArray().Skip(sub.indexStart).Take(sub.indexCount).Select(i => (int)i + sub.baseVertex).ToArray();
            if (raw.Index.Length == 0) return null;
            layouts.Add((byte)kinds.Count);
            foreach (var k in kinds) { layouts.Add((byte)k.what); layouts.Add((byte)k.format); layouts.Add((byte)k.many); }
            return raw;
        }
    }

    /// <summary>Each value turned into its new bytes; three of them get a fourth.</summary>
    private static byte[] Wide(float[] f, int n, int many, float fourth, System.Func<float, byte[]> turn)
    {
        int wide = many <= 2 ? 2 : 4, size = turn(0f).Length;
        if (size == 1) wide = 4;
        var v = new byte[n * wide * size];
        for (int i = 0; i < n; i++)
            for (int k = 0; k < wide; k++)
            {
                var b = turn(k < many ? f[i * many + k] : fourth);
                for (int s = 0; s < size; s++) v[(i * wide + k) * size + s] = b[s];
            }
        return v;
    }

    private static int Size(VertexAttributeFormat f)
    {
        switch (f)
        {
            case VertexAttributeFormat.Float32: case VertexAttributeFormat.UInt32: case VertexAttributeFormat.SInt32: return 4;
            case VertexAttributeFormat.Float16: case VertexAttributeFormat.UNorm16: case VertexAttributeFormat.SNorm16: case VertexAttributeFormat.UInt16: case VertexAttributeFormat.SInt16: return 2;
            default: return 1;
        }
    }
}
