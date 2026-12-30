using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using UA;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

/// <summary>
/// Puts up a map made by Tools/maps (Models/Maps/&lt;name&gt;.bytes, see mapfile.py): its meshes near and far, their
/// materials, the trees and things placed many times, colliders, lamps, ammunition, sandbags, the edge of the
/// playable land, the ways of the bots and the places it is photographed from.
/// </summary>
public static class MapImporter
{
    private static string Folder => Path.GetFullPath(Path.Combine(Application.dataPath, "..", "Models", "Maps"));
    private const string Out = "Assets/Generated/Maps";

    [Serializable] private class MeshInfo { public string name, material, group, model; public int vertices, indices, at, index, lod; public bool big, collide, cast; }
    [Serializable] private class ModelInfo { public string name; public float[] size; }
    [Serializable] private class PlaceInfo { public string model; public float[] at, crown, trunk; public float yaw, scale; public bool tree, far; }
    [Serializable] private class ViewInfo { public string name; public int time; public float[] eye, to; }
    [Serializable] private class PointInfo { public string kind; public float[] at, size; public float yaw; }
    [Serializable] private class Info { public MeshInfo[] meshes; public ModelInfo[] models; public PlaceInfo[] places; public ViewInfo[] views; public PointInfo[] points; public float[] size; }

    private class MapData { public Info Info; public byte[] Raw; public int Blob; }

    [StructLayout(LayoutKind.Sequential)]
    private struct Vertex { public Vector3 p; public sbyte nx, ny, nz, nw, tx, ty, tz, tw; public Color32 c; public Vector2 uv; }

    private static Vector3 V(float[] a) => new Vector3(a[0], a[1], a[2]);

    // ---------------------------------------------------------------- the file

    private static MapData Read(string name)
    {
        using var file = File.OpenRead(Path.Combine(Folder, name + ".bytes"));
        using var zip = new GZipStream(file, CompressionMode.Decompress);
        using var all = new MemoryStream();
        zip.CopyTo(all);
        var raw = all.ToArray();
        if (Encoding.ASCII.GetString(raw, 0, 4) != "UAM1") throw new Exception($"[Map] {name}.bytes is not a map file");
        int head = BitConverter.ToInt32(raw, 4);
        return new MapData { Info = JsonUtility.FromJson<Info>(Encoding.UTF8.GetString(raw, 8, head)), Raw = raw, Blob = 8 + head };
    }

    /// <summary>One mesh of the file, 32 bytes a corner (tangents worked out here), kept only on the graphics chip.</summary>
    private static Mesh MakeMesh(MapData d, MeshInfo m, bool tangents)
    {
        const int record = 28;
        var v = new Vertex[m.vertices];
        for (int i = 0, o = d.Blob + m.at; i < v.Length; i++, o += record)
        {
            v[i].p = new Vector3(BitConverter.ToSingle(d.Raw, o), BitConverter.ToSingle(d.Raw, o + 4), BitConverter.ToSingle(d.Raw, o + 8));
            v[i].uv = new Vector2(BitConverter.ToSingle(d.Raw, o + 12), BitConverter.ToSingle(d.Raw, o + 16));
            v[i].nx = (sbyte)d.Raw[o + 20]; v[i].ny = (sbyte)d.Raw[o + 21]; v[i].nz = (sbyte)d.Raw[o + 22];
            v[i].c = new Color32(d.Raw[o + 24], d.Raw[o + 25], d.Raw[o + 26], d.Raw[o + 27]);
        }
        var index = new int[m.indices];
        for (int i = 0, o = d.Blob + m.index; i < index.Length; i++) index[i] = m.big ? BitConverter.ToInt32(d.Raw, o + i * 4) : BitConverter.ToUInt16(d.Raw, o + i * 2);
        if (tangents) Tangents(v, index);
        var mesh = new Mesh { name = m.name };
        var layout = new List<VertexAttributeDescriptor>
        {
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.SNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.Tangent, VertexAttributeFormat.SNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2),
        };
        mesh.SetVertexBufferParams(v.Length, layout.ToArray());
        mesh.SetVertexBufferData(v, 0, 0, v.Length);
        if (m.big) { mesh.SetIndexBufferParams(index.Length, IndexFormat.UInt32); mesh.SetIndexBufferData(index, 0, 0, index.Length); }
        else
        {
            mesh.SetIndexBufferParams(index.Length, IndexFormat.UInt16);
            mesh.SetIndexBufferData(index.Select(i => (ushort)i).ToArray(), 0, 0, index.Length);
        }
        mesh.subMeshCount = 1;
        mesh.SetSubMesh(0, new SubMeshDescriptor(0, index.Length));
        mesh.RecalculateBounds();
        return mesh;
    }

    private static void Tangents(Vertex[] v, int[] index)
    {
        var t = new Vector3[v.Length];
        var b = new Vector3[v.Length];
        for (int i = 0; i < index.Length; i += 3)
        {
            int a = index[i], c = index[i + 1], e = index[i + 2];
            Vector3 p = v[c].p - v[a].p, q = v[e].p - v[a].p;
            Vector2 u = v[c].uv - v[a].uv, w = v[e].uv - v[a].uv;
            float det = u.x * w.y - w.x * u.y;
            if (Mathf.Abs(det) < 1e-12f) continue;
            float area = Vector3.Cross(p, q).magnitude / Mathf.Abs(det) * Mathf.Sign(det);
            var along = (p * w.y - q * u.y) * area;
            var up = (q * u.x - p * w.x) * area;
            t[a] += along; t[c] += along; t[e] += along;
            b[a] += up; b[c] += up; b[e] += up;
        }
        for (int i = 0; i < v.Length; i++)
        {
            var n = new Vector3(v[i].nx, v[i].ny, v[i].nz).normalized;
            var s = Vector3.ProjectOnPlane(t[i], n);
            s = s.sqrMagnitude > 1e-12f ? s.normalized : Vector3.Cross(n, Mathf.Abs(n.y) < 0.9f ? Vector3.up : Vector3.right).normalized;
            v[i].tx = (sbyte)Mathf.RoundToInt(s.x * 127f);
            v[i].ty = (sbyte)Mathf.RoundToInt(s.y * 127f);
            v[i].tz = (sbyte)Mathf.RoundToInt(s.z * 127f);
            v[i].tw = (sbyte)(Vector3.Dot(Vector3.Cross(n, s), b[i]) < 0f ? -127 : 127);
        }
    }

    /// <summary>No copy of the mesh kept for scripts in the phone's memory.</summary>
    private static void Close(Mesh mesh)
    {
        var so = new SerializedObject(mesh);
        var readable = so.FindProperty("m_IsReadable");
        if (readable != null) { readable.boolValue = false; so.ApplyModifiedPropertiesWithoutUndo(); }
    }

    // ---------------------------------------------------------------- pictures and materials

    private static readonly Dictionary<string, Material> materials = new Dictionary<string, Material>();
    private static readonly Dictionary<string, Color> means = new Dictionary<string, Color>();

    /// <summary>A picture of Models/Maps/textures brought into the project (with 'alpha', a second picture as its alpha); ImportRules knows the folder.</summary>
    private static Texture2D Picture(string name, string alpha = null)
    {
        AssetSetup.Folder(Out);
        string from = Path.Combine(Folder, "textures", name + ".jpg");
        if (!File.Exists(from)) return null;
        string path = $"{Out}/{name}{(alpha == null ? ".jpg" : ".png")}";
        string to = Path.GetFullPath(Path.Combine(Application.dataPath, "..", path));
        if (alpha == null)
        {
            if (!File.Exists(to) || File.GetLastWriteTimeUtc(to) < File.GetLastWriteTimeUtc(from) || new FileInfo(to).Length != new FileInfo(from).Length) File.Copy(from, to, true);
        }
        else
        {
            var colour = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            colour.LoadImage(File.ReadAllBytes(from));
            var second = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            second.LoadImage(File.ReadAllBytes(Path.Combine(Folder, "textures", alpha + ".jpg")));
            var pixels = colour.GetPixels32();
            var a = second.GetPixels32();
            int w = colour.width, h = colour.height, sw = second.width, sh = second.height;
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++) pixels[y * w + x].a = a[y * sh / h * sw + x * sw / w].r;
            var both = new Texture2D(w, h, TextureFormat.RGBA32, false);
            both.SetPixels32(pixels);
            File.WriteAllBytes(to, both.EncodeToPNG());
            foreach (var t in new[] { colour, second, both }) UnityEngine.Object.DestroyImmediate(t);
        }
        AssetDatabase.ImportAsset(path);
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }

    private static readonly Dictionary<string, Texture2D> pictures = new Dictionary<string, Texture2D>();
    private static Texture2D Pic(string name, string alpha = null)
    {
        string key = name + "|" + alpha;
        return pictures.TryGetValue(key, out var t) && t != null ? t : pictures[key] = Picture(name, alpha);
    }

    /// <summary>One over the mean colour (linear) of a picture: what is left of it when its own colour is taken out.</summary>
    private static Color OverMean(string name)
    {
        if (means.TryGetValue(name, out var m)) return m;
        var t = new Texture2D(2, 2, TextureFormat.RGBA32, false);
        t.LoadImage(File.ReadAllBytes(Path.Combine(Folder, "textures", name + ".jpg")));
        Vector3 sum = Vector3.zero;
        var px = t.GetPixels32();
        int n = 0;
        for (int i = 0; i < px.Length; i += 37, n++)
        {
            var c = ((Color)px[i]).linear;
            sum += new Vector3(c.r, c.g, c.b);
        }
        UnityEngine.Object.DestroyImmediate(t);
        sum /= Mathf.Max(1, n);
        return means[name] = new Color(1f / sum.x, 1f / sum.y, 1f / sum.z, 1f);
    }

    // a face, the metres its picture covers, what is under it, the metres of that
    private static readonly Dictionary<string, (string face, float metres, string under, float underMetres)> Layered = new Dictionary<string, (string, float, string, float)>
    {
        ["Kahgel"] = ("Kahgel", 3f, "MudBrick", 2f), ["Pakhsa"] = ("Pakhsa", 4.5f, "Pakhsa", 2.8f), ["MudBrick"] = ("MudBrick", 2f, "Kahgel", 3f), ["RiverStone"] = ("RiverStone", 3f, "Pakhsa", 4f),
        ["MudRoof"] = ("MudRoof", 4f, "Dust", 3f), ["Rubble"] = ("Pakhsa", 2.6f, "Dust", 3f), ["WarPlaster"] = ("WarPlaster", 3.5f, "MudBrick", 2f), ["WarConcrete"] = ("WarConcrete", 4f, "Dust", 3f),
        ["Paving"] = ("Paving", 3f, "Dust", 3f), ["Peaks"] = ("Hillside", 1f, "Snow", 1f),
        ["Plaster"] = ("Plaster", 3f, "WarPlaster", 3.5f), ["PlasterBlue"] = ("Plaster", 3f, "WarPlaster", 3.5f), ["PlasterOchre"] = ("Plaster", 3f, "WarPlaster", 3.5f), ["PlasterRose"] = ("Plaster", 3f, "WarPlaster", 3.5f), ["CityBrick"] = ("MudBrick", 1.7f, "WarPlaster", 3f),
        ["Ashlar"] = ("Ashlar", 3f, "Pakhsa", 4.5f), ["Meadow"] = ("Meadow", 1f, "Hillside", 0.8f), ["MeadowGreen"] = ("Meadow", 1f, "Hillside", 0.8f), ["MeadowPeaks"] = ("Meadow", 1f, "Snow", 1f),
    };
    // faces nothing has happened to, with nothing under them (UA/Layers with _CLEAN: half the pictures)
    private static readonly Dictionary<string, (string face, float metres)> Clean = new Dictionary<string, (string, float)>
    {
        ["Lime"] = ("Lime", 3f), ["AzulBlue"] = ("Lime", 3f), ["Ochre"] = ("Lime", 3f), ["Almagra"] = ("Lime", 3f), ["Tapia"] = ("Tapia", 4.8f), ["Pebbles"] = ("Pebbles", 1.25f), ["Coffer"] = ("Coffer", 1.2f), ["Sebka"] = ("Sebka", 0.66f),
        ["Terracotta"] = ("Terracotta", 2.4f), ["RoofTiles"] = ("RoofTiles", 2.6f), ["Stucco"] = ("Stucco", 2.4f), ["Zellige"] = ("Zellige", 0.9f), ["Marble"] = ("Marble", 3f), ["MarblePink"] = ("Marble", 3f), ["MarbleBlue"] = ("Marble", 3f), ["Hedge"] = ("Hedge", 1.3f),
    };
    // the washes of colour on the city's plaster (linear)
    private static readonly Dictionary<string, Color> Tints = new Dictionary<string, Color>
    {
        ["Plaster"] = new Color(0.90f, 0.86f, 0.78f), ["PlasterBlue"] = new Color(0.52f, 0.74f, 0.78f), ["PlasterOchre"] = new Color(0.94f, 0.72f, 0.42f), ["PlasterRose"] = new Color(0.90f, 0.63f, 0.52f), ["CityBrick"] = new Color(0.95f, 0.80f, 0.68f),
        ["Almagra"] = new Color(0.62f, 0.17f, 0.10f), ["MarblePink"] = new Color(0.92f, 0.62f, 0.55f), ["MarbleBlue"] = new Color(0.50f, 0.60f, 0.70f),
        ["AzulBlue"] = new Color(0.10f, 0.24f, 0.55f), ["Ochre"] = new Color(0.80f, 0.42f, 0.10f), ["MeadowGreen"] = new Color(0.74f, 1.04f, 0.60f),
    };
    // plain things: the picture, its metres, how smooth
    private static readonly Dictionary<string, (string face, float metres, float smooth)> Plain = new Dictionary<string, (string, float, float)>
    {
        ["Wood"] = ("OldWood", 2.6f, 0.18f), ["Reed"] = ("OldWood", 1.3f, 0.05f), ["Door"] = ("Door", 1f, 0.22f), ["DoorBlue"] = ("DoorBlue", 1f, 0.28f), ["DoorGreen"] = ("DoorGreen", 1f, 0.28f), ["Carpet"] = ("Carpet", 1f, 0.05f), ["Silk"] = ("Silk", 1f, 0.2f), ["DoorPalace"] = ("DoorPalace", 1f, 0.3f),
        ["Floor"] = ("Dust", 3f, 0.05f), ["Cloth"] = ("Cloth", 1f, 0.06f), ["Awning"] = ("Awning", 1f, 0.06f), ["Hills"] = ("Hillside", 1f, 0.05f), ["Bark"] = ("Bark", 1.6f, 0.08f), ["Props"] = ("Props", 1f, 0.3f),
    };

    // stone cut and rubbed, glaze: they shine a little
    private static readonly Dictionary<string, float> Polish = new Dictionary<string, float>
    {
        ["RiverStone"] = 0.2f, ["Paving"] = 0.2f, ["Marble"] = 0.55f, ["MarblePink"] = 0.68f, ["MarbleBlue"] = 0.68f, ["Zellige"] = 0.6f, ["Ashlar"] = 0.12f, ["RoofTiles"] = 0.12f, ["Terracotta"] = 0.32f, ["Coffer"] = 0.22f, ["Pebbles"] = 0.25f, ["Lime"] = 0.08f,
    };

    /// <summary>What the ground is made of where its picture's alpha says so: weeds, or a city's paving.</summary>
    private static string firstGrain = "Dust", secondGrain = "Weeds";

    private static bool Leafy(string material) => material == "Leaves" || material == "Blooms";
    private static bool Bumpy(string material) => !Leafy(material) && material != "Water" && material != "Pool" && material != "Country";   // needs tangents

    private static Material MakeMaterial(string map, string name)
    {
        string key = name == "Land" || name == "Country" ? $"{map}_{name}" : name;
        if (materials.TryGetValue(key, out var made) && made != null) return made;
        // Steel City's own materials, for the Old Town
        if (name.StartsWith("CL_")) return materials[key] = CityLordBuilder.MaterialNamed(name.Substring(3)) ?? throw new Exception("[Map] Steel City has no material " + name);
        if (name == "Water") return materials[key] = AssetSetup.WaterMat("Maps_Stream", new Color(0.060f, 0.105f, 0.085f), new Color(0.23f, 0.27f, 0.19f), 2.2f, 0.10f, new Vector3(1f, 0.55f, 0.1f));
        if (name == "Pool") return materials[key] = AssetSetup.WaterMat("Maps_Pool", new Color(0.030f, 0.125f, 0.130f), new Color(0.16f, 0.38f, 0.36f), 2.4f, 0.10f);
        string path = $"{AssetSetup.Generated}/Materials/Maps_{key}.mat";
        string shader = name == "Land" ? "UA/Terrain" : name == "Country" ? "UA/Country" : Leafy(name) ? "UA/Foliage" : Layered.ContainsKey(name) || Clean.ContainsKey(name) ? "UA/Layers" : "UA/Surface";
        var m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null) AssetDatabase.CreateAsset(m = new Material(Shader.Find(shader)), path);
        else m.shader = Shader.Find(shader);
        m.enableInstancing = true;
        if (name == "Land")
        {
            m.enableInstancing = false;
            m.mainTexture = Pic(map + "_ground", map + "_ground_a");
            m.SetTexture("_GrainA", Pic(firstGrain));
            m.SetTexture("_GrainAN", Pic(firstGrain + "_n"));
            m.SetTexture("_GrainB", Pic(secondGrain));
            m.SetTexture("_GrainBN", Pic(secondGrain + "_n"));
            m.SetVector("_Tiles", new Vector4(firstGrain == "Asphalt" ? 4f : 3f, secondGrain == "Paving" ? 3f : 2.5f, 0.9f, 1.1f));
            m.SetVector("_MeanA", OverMean(firstGrain));
            m.SetVector("_MeanB", OverMean(secondGrain));
            m.SetFloat("_Smooth", 0.06f);
        }
        else if (name == "Country")
        {
            m.enableInstancing = false;
            m.mainTexture = Pic(map + "_country", map + "_country_a");
            bool dry = map == "Village";
            m.SetTexture("_Crowns", Pic(dry ? "Slopes" : "Crowns"));
            m.SetTexture("_Cliff", Pic("Cliff"));
            m.SetVector("_Tiles", new Vector4(dry ? 110f : 62f, 120f, 0.8f, 0f));
        }
        else if (Leafy(name))
        {
            m.mainTexture = Pic(name, name + "_a");
            m.SetFloat("_Tree", 1f);
            m.EnableKeyword("_TREE");
            m.SetFloat("_Cutoff", 0.42f);
            m.SetFloat("_Wrap", 0.45f);
            m.SetFloat("_Through", 0.4f);
        }
        else if (Clean.TryGetValue(name, out var c))
        {
            m.mainTexture = Pic(c.face);
            m.mainTextureScale = Vector2.one / c.metres;
            m.color = Tints.TryGetValue(name, out var tint) ? tint.gamma : Color.white;
            m.SetTexture("_BumpMap", Pic(c.face + "_n"));
            m.EnableKeyword("_CLEAN");
            var patches = AssetSetup.ExtraTex("MacroNoise.png");
            if (patches != null) m.SetTexture("_Patches", patches);
            m.SetFloat("_PatchTile", c.metres / 23f);
            m.SetFloat("_Smooth", Polish.TryGetValue(name, out float polish) ? polish : 0.05f);
        }
        else if (Layered.TryGetValue(name, out var l))
        {
            bool height = File.Exists(Path.Combine(Folder, "textures", l.face + "_h.jpg"));
            m.mainTexture = Pic(l.face, height ? l.face + "_h" : null);
            m.mainTextureScale = Vector2.one / l.metres;
            m.color = Tints.TryGetValue(name, out var wash) ? wash.gamma : Color.white;
            m.SetTexture("_BumpMap", Pic(l.face + "_n"));
            // (what is under a face is itself a face elsewhere: the same picture, not a second copy)
            bool same = Layered.ContainsKey(l.under) && File.Exists(Path.Combine(Folder, "textures", l.under + "_h.jpg"));
            m.SetTexture("_Under", Pic(l.under, same ? l.under + "_h" : null));
            m.SetTexture("_UnderN", Pic(l.under + "_n"));
            m.SetFloat("_UnderTile", l.metres / l.underMetres);
            var large = AssetSetup.ExtraTex("MacroNoise.png");
            if (large != null) m.SetTexture("_Patches", large);
            m.SetFloat("_PatchTile", name == "Peaks" || name == "MeadowPeaks" ? 0.4f : l.metres / 23f);
            m.SetFloat("_Smooth", Polish.TryGetValue(name, out float shine) ? shine : 0.05f);
        }
        else
        {
            m.SetFloat("_Metallic", 0f);
            if (Plain.TryGetValue(name, out var p))
            {
                m.color = Color.white;
                m.mainTexture = Pic(p.face);
                m.mainTextureScale = Vector2.one / p.metres;
                var n = Pic(p.face + "_n");
                if (n != null) { m.SetTexture("_BumpMap", n); m.EnableKeyword("_NORMALMAP"); }
                m.SetFloat("_Glossiness", p.smooth);
            }
            else if (name == "Gold")
            {
                m.color = new Color(0.90f, 0.74f, 0.44f);
                m.SetFloat("_Metallic", 0.55f);
                m.SetFloat("_Glossiness", 0.62f);
            }
            else
            {
                if (name != "Iron") Debug.LogWarning($"[Map] no picture for the material {name}");
                m.color = new Color(0.13f, 0.125f, 0.12f);
                m.SetFloat("_Glossiness", 0.4f);
            }
        }
        EditorUtility.SetDirty(m);
        return materials[key] = m;
    }

    /// <summary>The same leaves for grass, which thins out before its square is no longer drawn (no patch of it comes up at once).</summary>
    private static Material Grassy(Material leaves)
    {
        string path = $"{AssetSetup.Generated}/Materials/{leaves.name}_Grass.mat";
        if (materials.TryGetValue(path, out var made) && made != null) return made;
        var m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null) AssetDatabase.CreateAsset(m = new Material(leaves), path);
        else m.CopyPropertiesFromMaterial(leaves);
        m.SetFloat("_Thins", 1f);
        EditorUtility.SetDirty(m);
        return materials[path] = m;
    }

    // ---------------------------------------------------------------- a tree for a map made another way

    private static readonly Dictionary<string, (float high, List<(int lod, string material, Mesh mesh)> parts)> plants = new Dictionary<string, (float, List<(int, string, Mesh)>)>();

    private static readonly Dictionary<string, List<(int lod, string material, Mesh mesh)>> things = new Dictionary<string, List<(int, string, Mesh)>>();

    /// <summary>One of the modelled things (Models/Maps/Props.bytes: pots, sacks, crates of fruit) for another map; 'solid': in the way.</summary>
    public static GameObject Thing(string model, Transform parent, Vector3 at, float yaw, float scale = 1f, bool solid = false)
    {
        if (!things.TryGetValue(model, out var parts) || parts[0].mesh == null)
        {
            var data = Read("Props");
            AssetSetup.Folder(Out);
            things[model] = parts = new List<(int, string, Mesh)>();
            foreach (var m in data.Info.meshes.Where(m => m.model == model))
            {
                var mesh = MakeMesh(data, m, Bumpy(m.material));
                AssetDatabase.CreateAsset(mesh, $"{Out}/thing_{model}_{m.lod}_{m.material}.asset");
                Close(mesh);
                parts.Add((m.lod, m.material, mesh));
            }
            if (parts.Count == 0) throw new Exception("[Map] no such thing: " + model);
        }
        var go = new GameObject(model);
        go.transform.SetParent(parent, false);
        go.transform.SetPositionAndRotation(at, Quaternion.Euler(0f, yaw, 0f));
        go.transform.localScale = Vector3.one * scale;
        List<Renderer> near = new List<Renderer>(), far = new List<Renderer>();
        foreach (var (lod, material, mesh) in parts)
        {
            var part = new GameObject(mesh.name);
            part.transform.SetParent(go.transform, false);
            part.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = part.AddComponent<MeshRenderer>();
            r.sharedMaterial = MakeMaterial("Zahra", material);
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            (lod == 0 ? near : far).Add(r);
        }
        var b = parts[0].mesh.bounds;
        float size = Mathf.Max(b.size.x, b.size.y, b.size.z) * scale;
        Levels(go, near, far, 9f + size * 4f, ThingEnd(size));
        if (solid)
        {
            var box = go.AddComponent<BoxCollider>();
            box.center = b.center;
            box.size = b.size;
        }
        return go;
    }

    /// <summary>One of Al-Zahra's trees (cypress, palm, orange) for another map, as tall as asked, its trunk in the way.</summary>
    public static GameObject Plant(string kind, Transform parent, Vector3 at, float height, System.Random random)
    {
        string model = $"{kind}_{random.Next(3)}";
        if (!plants.TryGetValue(model, out var tree) || tree.parts[0].mesh == null)
        {
            var data = Read("Zahra");
            AssetSetup.Folder(Out);
            tree = (data.Info.models.First(m => m.name == model).size[1], new List<(int, string, Mesh)>());
            foreach (var m in data.Info.meshes.Where(m => m.model == model))
            {
                var mesh = MakeMesh(data, m, Bumpy(m.material));
                AssetDatabase.CreateAsset(mesh, $"{Out}/plant_{model}_{m.lod}_{m.material}.asset");
                Close(mesh);
                tree.parts.Add((m.lod, m.material, mesh));
            }
            plants[model] = tree;
        }
        var go = new GameObject("Tree_" + model);
        go.transform.SetParent(parent, false);
        go.transform.SetPositionAndRotation(at - Vector3.up * 0.05f, Quaternion.Euler(0f, (float)random.NextDouble() * 360f, 0f));
        go.transform.localScale = Vector3.one * (height / Mathf.Max(0.5f, tree.high));
        List<Renderer> near = new List<Renderer>(), far = new List<Renderer>();
        foreach (var (lod, material, mesh) in tree.parts)
        {
            var part = new GameObject(mesh.name);
            part.transform.SetParent(go.transform, false);
            part.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = part.AddComponent<MeshRenderer>();
            r.sharedMaterial = MakeMaterial("Zahra", material);
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            (lod == 0 ? near : far).Add(r);
        }
        Levels(go, near, far, 26f, Always);
        var trunk = go.AddComponent<CapsuleCollider>();
        trunk.radius = 0.22f / go.transform.localScale.x;
        trunk.height = tree.high * 0.8f;
        trunk.center = Vector3.up * tree.high * 0.4f;
        LightVolume.Crowns.Add((at + Vector3.up * height * 0.55f, height * (kind == "cypress" ? 0.12f : 0.3f), 0.7f));
        return go;
    }

    // ---------------------------------------------------------------- the map

    // Nothing that can be seen is taken away: walls, roofs, gates and trees stay to the end of the sight in their plain
    // form, and a thing goes only when it is no more than a few points of the picture.
    private const float Always = 1400f, HangingChange = 90f;
    public const float GrassEnd = 66f;
    private static float ThingEnd(float size) => Mathf.Clamp(size * 150f, 45f, 600f);

    /// <summary>How far away (m) a thing of that size takes a share of the picture's height, as LODGroup counts it (60 degrees).</summary>
    private static float Share(float size, float distance) => Mathf.Clamp(size / (1.1547f * distance), 0.001f, 0.98f);

    private static void Levels(GameObject go, List<Renderer> near, List<Renderer> far, float change, float end)
    {
        var group = go.AddComponent<LODGroup>();
        group.SetLODs(new[] { new LOD(0.5f, near.ToArray()) });
        group.RecalculateBounds();
        float size = group.size;
        var lods = new List<LOD>();
        if (far != null && far.Count > 0)
        {
            float first = Share(size, change), last = Mathf.Min(Share(size, end), first * 0.9f);
            lods.Add(new LOD(first, near.ToArray()));
            lods.Add(new LOD(last, far.ToArray()));
        }
        else lods.Add(new LOD(Share(size, end), near.ToArray()));
        group.SetLODs(lods.ToArray());
        group.RecalculateBounds();
    }

    // things too small to be in anybody's way
    private static readonly HashSet<string> Loose = new HashSet<string> { "brass", "can", "jug", "bucket", "jerrycan", "basket", "pot_c" };

    /// <summary>The map's file put up: returns its root (named Map_name), with everything but the light and the ways of the bots.</summary>
    private static Transform Assemble(string map, MapData data, List<Renderer> night, HashSet<Renderer> own)
    {
        var info = data.Info;
        var root = new GameObject("Map_" + map).transform;
        AssetSetup.Folder(Out);
        string assets = $"{Out}/{map}_meshes.asset";
        AssetDatabase.DeleteAsset(assets);
        bool first = true;
        Mesh Keep(Mesh mesh)
        {
            if (first) { AssetDatabase.CreateAsset(mesh, assets); first = false; }
            else AssetDatabase.AddObjectToAsset(mesh, assets);
            Close(mesh);
            return mesh;
        }
        MeshRenderer Show(Transform parent, string name, Mesh mesh, Material material, bool cast)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = cast ? ShadowCastingMode.On : ShadowCastingMode.Off;
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            own.Add(r);
            return r;
        }

        // the land and the buildings
        long corners = 0, triangles = 0;
        foreach (var g in info.meshes.Where(m => string.IsNullOrEmpty(m.model)).GroupBy(m => m.lod == -1 ? m.name : m.group))
        {
            var holder = new GameObject(g.Key).transform;
            holder.SetParent(root, false);
            var near = new List<Renderer>();
            var far = new List<Renderer>();
            int kind = g.First().lod;
            foreach (var m in g)
            {
                var material = m.lod == 2 ? Grassy(MakeMaterial(map, m.material)) : MakeMaterial(map, m.material);
                var mesh = Keep(MakeMesh(data, m, Bumpy(m.material)));
                corners += m.vertices;
                triangles += m.indices / 3;
                var r = Show(holder, m.name, mesh, material, m.cast);
                (m.lod == 1 ? far : near).Add(r);
                if (m.collide && m.lod != 1) r.gameObject.AddComponent<MeshCollider>().sharedMesh = mesh;
            }
            // (doors, beams and awnings: squares of their own, g.Key "t..")
            if (kind == 2) Levels(holder.gameObject, near, null, 0f, GrassEnd);
            else if (far.Count > 0) Levels(holder.gameObject, near, far, g.Key.StartsWith("t") ? HangingChange : 44f, Always);
            else if (kind == 0) Levels(holder.gameObject, near, null, 0f, ThingEnd(1.2f));
        }

        // trees and things: each model once, stood where the file says
        var things = Read("Props");
        var models = new Dictionary<string, List<(int lod, string material, Mesh mesh)>>();
        var wanted = new HashSet<string>(info.places.Select(p => p.model));
        foreach (var source in new[] { data, things })
            foreach (var m in source.Info.meshes)
            {
                if (string.IsNullOrEmpty(m.model) || !wanted.Contains(m.model)) continue;
                if (!models.TryGetValue(m.model, out var parts)) models[m.model] = parts = new List<(int, string, Mesh)>();
                if (parts.Any(q => q.lod == m.lod && q.material == m.material)) continue;
                parts.Add((m.lod, m.material, Keep(MakeMesh(source, m, Bumpy(m.material)))));
            }
        var nature = new GameObject("Nature").transform;
        nature.SetParent(root, false);
        var stuff = new GameObject("Things").transform;
        stuff.SetParent(root, false);
        var missing = new HashSet<string>();
        foreach (var p in info.places)
        {
            if (p.model.StartsWith("CL:"))
            {
                // one of Steel City's pieces
                if (CityLordBuilder.Place(p.model.Substring(3), stuff, V(p.at), p.yaw, true, p.scale) == null) missing.Add(p.model);
                continue;
            }
            if (!models.TryGetValue(p.model, out var parts)) { missing.Add(p.model); continue; }
            var t = new GameObject(p.model).transform;
            t.SetParent(p.tree ? nature : stuff, false);
            t.SetPositionAndRotation(V(p.at), Quaternion.Euler(0f, p.yaw, 0f));
            t.localScale = Vector3.one * p.scale;
            var near = new List<Renderer>();
            var far = new List<Renderer>();
            foreach (var (lod, material, mesh) in parts)
            {
                if (p.far && lod == 0) continue;
                var r = Show(t, mesh.name, mesh, MakeMaterial(map, material), !p.far);
                if (p.far) r.gameObject.layer = Settings.SceneryLayer;
                (lod == 0 ? near : far).Add(r);
            }
            if (p.far) continue;
            float size = near.Count > 0 ? near.Max(r => Mathf.Max(r.bounds.size.x, r.bounds.size.y, r.bounds.size.z)) : 1f;
            if (near.Count == 0) { near = far; far = null; }
            if (p.tree) Levels(t.gameObject, near, far, 26f, Always);
            else Levels(t.gameObject, near, far, 9f + size * 4f, ThingEnd(size));
            if (p.tree)
            {
                if (p.trunk.Length > 1)
                {
                    var c = t.gameObject.AddComponent<CapsuleCollider>();
                    c.radius = p.trunk[0] / p.scale;
                    c.height = p.trunk[1] / p.scale;
                    c.center = Vector3.up * (c.height * 0.5f - 0.1f);
                }
                if (p.crown.Length > 2 && p.crown[2] > 0f) LightVolume.Crowns.Add((V(p.at) + Vector3.up * p.crown[0], p.crown[1], p.crown[2]));
            }
            else if (!Loose.Contains(p.model))
            {
                var simple = parts.Where(q => q.lod == 1).Select(q => q.mesh).FirstOrDefault() ?? parts[0].mesh;
                t.gameObject.AddComponent<MeshCollider>().sharedMesh = simple;
            }
        }
        if (missing.Count > 0) Debug.LogError($"[Map] Error: {map} asks for things nobody made: {string.Join(", ", missing)}");
        Physics.SyncTransforms();

        // lamps, ammunition, sandbags
        var supply = new GameObject("Supply").transform;
        supply.SetParent(root, false);
        int weak = 0;
        foreach (var p in info.points)
        {
            var at = V(p.at);
            if (p.kind == "break" || p.kind == "boards")
            {
                // walled up or boarded up: a blast opens it (Breakable)
                var size = V(p.size);
                byte what = p.kind == "boards" ? Breakable.Boards : Breakable.Wall;
                int seed = 100 + weak++;
                var r = Show(supply, "Breakable", Keep(Breakable.Whole(size, seed, what)), MakeMaterial(map, what == Breakable.Boards ? "Wood" : "MudBrick"), true);
                r.transform.SetPositionAndRotation(at, Quaternion.Euler(0f, p.yaw, 0f));
                var box = r.gameObject.AddComponent<BoxCollider>();
                box.center = Vector3.up * size.y * 0.5f;
                box.size = size;
                var b = r.gameObject.AddComponent<Breakable>();
                b.Size = size; b.Seed = seed; b.Kind = what;
                continue;
            }
            if (p.kind == "fence")
            {
                // where the walls of the city end nobody goes on
                var fence = new GameObject("Fence") { layer = World.FenceLayer };
                fence.transform.SetParent(root, false);
                fence.transform.SetPositionAndRotation(at, Quaternion.Euler(0f, p.yaw, 0f));
                var box = fence.AddComponent<BoxCollider>();
                box.size = V(p.size);
                box.center = Vector3.up * box.size.y * 0.5f;
                continue;
            }
            if (p.kind != "lamp" && Physics.Raycast(at + Vector3.up * 1.6f, Vector3.down, out var hit, 5f, World.EnvMask, QueryTriggerInteraction.Ignore)) at = hit.point;
            if (p.kind == "ammo") Obstacles.AmmoChest(supply, at, p.yaw);
            else if (p.kind == "bags")
            {
                // laid on the ground as it runs: turned to its slope, and a little into it, so nothing hangs in the air
                Vector3 normal = Vector3.zero, foot = at;
                float gap = 0f;
                var around = new List<Vector3>();
                for (int i = 0; i < 12; i++)
                    if (Physics.Raycast(at + Quaternion.Euler(0f, i * 30f, 0f) * new Vector3(0f, 1.6f, 1.7f), Vector3.down, out var side, 4f, World.EnvMask, QueryTriggerInteraction.Ignore))
                    {
                        normal += side.normal;
                        around.Add(side.point);
                    }
                int before = supply.childCount;
                Obstacles.SandbagBunker(supply, at, p.yaw);
                if (around.Count > 5 && normal.normalized.y > 0.8f && supply.childCount > before)
                {
                    normal.Normalize();
                    foreach (var q in around) gap = Mathf.Max(gap, Vector3.Dot(at - q, normal));
                    var made = supply.GetChild(supply.childCount - 1);
                    made.rotation = Quaternion.FromToRotation(Vector3.up, normal) * made.rotation;
                    made.position = foot - normal * Mathf.Min(gap * 0.7f + 0.03f, 0.35f);
                    Physics.SyncTransforms();
                }
            }
            else if (p.kind == "lamp") NightLights.Lamp(supply, at, new Vector3(0.17f, 0.25f, 0.17f), night, 2.4f);
        }

        // the end of the land one can walk on (none: a country only seen from another map)
        float edge = info.size[1] + 1f;
        for (int i = 0; i < 4 && info.size[1] > 0f; i++)
        {
            var wall = new GameObject("Edge") { layer = World.FenceLayer };
            wall.transform.SetParent(root, false);
            var way = Quaternion.Euler(0f, 90f * i, 0f) * Vector3.forward;
            wall.transform.position = way * edge + Vector3.up * 20f;
            wall.AddComponent<BoxCollider>().size = i % 2 == 0 ? new Vector3(edge * 2f, 90f, 1f) : new Vector3(1f, 90f, edge * 2f);
        }
        AssetDatabase.SaveAssets();
        Debug.Log($"[Map] {map}: {info.meshes.Length} meshes, {corners / 1000} thousand corners, {triangles / 1000} thousand triangles near and far, {info.places.Length} trees and things, {weak} walls that break, {(new FileInfo(assets).Length + 0f) / 1e6f:0.0} MB of meshes");
        return root;
    }

    /// <summary>The country round a map made another way: seen, never reached. Returns what is drawn, so that nothing merges it.</summary>
    public static HashSet<Renderer> Country(string file, Transform parent)
    {
        var own = new HashSet<Renderer>();
        Assemble(file, Read(file), new List<Renderer>(), own).SetParent(parent, true);
        return own;
    }

    /// <summary>The great picture of a country (its alpha: the grain), for ground that goes over into it.</summary>
    public static Texture2D CountryPicture(string file) => Pic(file + "_country", file + "_country_a");

    /// <summary>One of the maps' materials for another map (a striped cloth, a wall of brick).</summary>
    public static Material Shared(string name) => MakeMaterial("Zahra", name);

    public static MapLayout Build(string map, string title, (float x, float z, Vector3 readers, string arabic, string english)[] boards, Func<Vector3, bool> spawn, float far = 1150f, string grain = "Weeds", bool gilt = false, string first = "Dust")
    {
        firstGrain = first;
        secondGrain = grain;
        var night = new List<Renderer>();
        var own = new HashSet<Renderer>();
        var data = Read(map);
        var root = Assemble(map, data, night, own);
        var places = new GameObject("Boards").transform;
        places.SetParent(root, false);
        foreach (var b in boards) Signboards.Stand(places, new Vector3(b.x, 0f, b.z), b.readers, b.arabic, b.english, !gilt);
        float play = data.Info.size[1];
        var layout = new MapLayout
        {
            Name = title, Root = root.gameObject, Center = Vector3.zero, Radius = play, Far = far,
            Views = data.Info.views.Select(v => new MapView(v.name, v.time, V(v.eye), V(v.to))).ToArray(),
        };
        NavMaker.Build(layout, play - 0.5f, spawn);
        root.gameObject.AddComponent<MapScene>().NightLights = MapOptimizer.Merge(root, map, own, night).ToArray();
        Debug.Log($"[Map] {map} stands: {root.GetComponentsInChildren<Renderer>().Length} renderers");
        return layout;
    }
}
