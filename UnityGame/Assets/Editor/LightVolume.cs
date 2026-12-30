using System.Collections.Generic;
using System.Linq;
using UA;
using Unity.Collections;
using Unity.Jobs;
using UnityEditor;
using UnityEngine;

/// <summary>
/// The light of a finished map, worked out once when the game is built: for a grid of points about a metre
/// apart, how much of the sky each sees (red) and whether the sun reaches it by day (green), in the evening (blue)
/// and at night, the moon (alpha), with rays against the map's own colliders (and the crowns of its trees). The
/// materials read it (Shaders/UACore.cginc): dark rooms, shaded alleys and corners, the light thrown back by sunny
/// walls, and the shadows of the sun beyond the real ones, at the price of one look into a small 3D picture.
/// </summary>
public static class LightVolume
{
    private const int SkyRays = 40, SunRays = 5;
    private const float Reach = 60f;

    /// <summary>Crowns of trees and other things without a collider that still throw a shadow: spheres (centre, radius, how thick 0..1).</summary>
    public static readonly List<(Vector3 centre, float radius, float thick)> Crowns = new List<(Vector3, float, float)>();

    /// <summary>The light of a map in its place among the layouts: its playable part and a little round it, from under the lowest ground to over the roofs.</summary>
    public static void Bake(MapLayout map, int layout)
    {
        var scene = map.Root.GetComponent<MapScene>();
        if (scene == null) return;
        Physics.SyncTransforms();
        float half = map.Radius + 14f;
        float low = float.MaxValue, high = float.MinValue;
        foreach (var c in map.Root.GetComponentsInChildren<Collider>())
        {
            if (c.gameObject.layer == World.FenceLayer || c.isTrigger) continue;
            var b = c.bounds;
            if (b.max.x < map.Center.x - half || b.min.x > map.Center.x + half || b.max.z < map.Center.z - half || b.min.z > map.Center.z + half) continue;
            // (the land itself reaches up into the hills round the map: its height where people walk counts)
            if (Mathf.Max(b.size.x, b.size.z) < 60f) { low = Mathf.Min(low, b.min.y); high = Mathf.Max(high, b.max.y); }
        }
        foreach (var w in map.Waypoints) { low = Mathf.Min(low, w.y - 1f); high = Mathf.Max(high, w.y + 3f); }
        low = Mathf.Max(low, map.Waypoints.Length > 0 ? map.Waypoints.Min(w => w.y) - 6f : low);
        high = Mathf.Min(high + 2f, low + 44f);
        var area = new Bounds();
        area.SetMinMax(new Vector3(map.Center.x - half, low, map.Center.z - half), new Vector3(map.Center.x + half, high, map.Center.z + half));
        Bake(scene, layout, area, half > 110f ? 1.25f : 1f, high - low > 26f ? 1f : 0.8f);
    }

    public static void Bake(MapScene map, int layout, Bounds area, float cell = 1f, float cellY = 0.8f)
    {
        var watch = System.Diagnostics.Stopwatch.StartNew();
        Physics.SyncTransforms();
        // the crowns as colliders of their own while the light is worked out
        var crowns = new GameObject("CrownsForLight");
        foreach (var (c, r, _) in Crowns)
        {
            var s = crowns.AddComponent<SphereCollider>();
            s.center = c;
            s.radius = r;
        }
        var leafy = new HashSet<int>(crowns.GetComponents<Collider>().Select(c => c.GetInstanceID()));
        Physics.SyncTransforms();
        int nx = Mathf.Clamp(Mathf.CeilToInt(area.size.x / cell), 8, 320), ny = Mathf.Clamp(Mathf.CeilToInt(area.size.y / cellY), 4, 64), nz = Mathf.Clamp(Mathf.CeilToInt(area.size.z / cell), 8, 320);
        var min = area.min;
        var size = new Vector3(nx * cell, ny * cellY, nz * cell);
        int count = nx * ny * nz;
        var dirs = new List<Vector3>();
        for (int i = 0; i < SkyRays; i++)
        {
            // evenly over the upper half, a little more from high up (the sky there counts more)
            float y = Mathf.Pow((i + 0.5f) / SkyRays, 0.8f), r = Mathf.Sqrt(1f - y * y), a = i * 2.39996323f;
            dirs.Add(new Vector3(Mathf.Cos(a) * r, y, Mathf.Sin(a) * r));
        }
        for (int t = 0; t < 3; t++)
        {
            var sun = Skies.SunDirection(Skies.For(layout, t));
            var side = Vector3.Cross(sun, Vector3.up).normalized;
            var up = Vector3.Cross(side, sun);
            for (int k = 0; k < SunRays; k++)
            {
                float a = k * Mathf.PI * 2f / (SunRays - 1), r = k == SunRays - 1 ? 0f : 0.025f;   // a soft edge
                dirs.Add((sun + side * (Mathf.Cos(a) * r) + up * (Mathf.Sin(a) * r)).normalized);
            }
        }
        int per = dirs.Count;
        var sky = new float[count];
        var suns = new float[3][] { new float[count], new float[count], new float[count] };
        var inside = new bool[count];
        const int slice = 6000;   // points a batch
        var thick = crowns.GetComponents<Collider>().Select((c, i) => (c.GetInstanceID(), Crowns[i].thick)).ToDictionary(x => x.Item1, x => x.Item2);
        var query = new QueryParameters(World.EnvMask, false, QueryTriggerInteraction.Ignore, true);
        for (int start = 0; start < count; start += slice)
        {
            int n = Mathf.Min(slice, count - start);
            var commands = new NativeArray<RaycastCommand>(n * per, Allocator.TempJob);
            var hits = new NativeArray<RaycastHit>(n * per, Allocator.TempJob);
            for (int p = 0; p < n; p++)
            {
                int i = start + p;
                int x = i % nx, y = i / nx % ny, z = i / (nx * ny);
                var at = min + new Vector3((x + 0.5f) * cell, (y + 0.5f) * cellY, (z + 0.5f) * cell);
                for (int d = 0; d < per; d++) commands[p * per + d] = new RaycastCommand(at, dirs[d], query, d < SkyRays ? Reach : 160f);
            }
            RaycastCommand.ScheduleBatch(commands, hits, 256).Complete();
            for (int p = 0; p < n; p++)
            {
                float open = 0f, back = 0f;
                for (int d = 0; d < per; d++)
                {
                    var h = hits[p * per + d];
                    int id = h.colliderInstanceID;
                    float through = id == 0 ? 1f : leafy.Contains(id) ? 1f - thick[id] : 0f;
                    if (id != 0 && through == 0f && d < SkyRays && Vector3.Dot(h.normal, dirs[d]) > 0.05f) back++;   // the inner side of a wall
                    if (d < SkyRays)
                    {
                        // a roof far above still lets light in from the sides: far hits count a little as sky
                        if (id != 0 && through == 0f) through = 0.35f * Mathf.Clamp01((h.distance - 12f) / 40f);
                        open += through;
                    }
                    else suns[(d - SkyRays) / SunRays][start + p] += through / SunRays;
                }
                sky[start + p] = open / SkyRays;
                inside[start + p] = back > SkyRays * 0.3f;
            }
            commands.Dispose();
            hits.Dispose();
        }
        // points inside walls and the ground: the mean of their neighbours in the open, a few steps in
        var all = new[] { sky, suns[0], suns[1], suns[2] };
        for (int pass = 0; pass < 3; pass++)
        {
            var still = (bool[])inside.Clone();
            for (int z = 0; z < nz; z++)
                for (int y = 0; y < ny; y++)
                    for (int x = 0; x < nx; x++)
                    {
                        int i = x + nx * (y + ny * z);
                        if (!inside[i]) continue;
                        float w = 0f, a = 0f, b = 0f, c = 0f, e = 0f;
                        for (int dz = -1; dz <= 1; dz++)
                            for (int dy = -1; dy <= 1; dy++)
                                for (int dx = -1; dx <= 1; dx++)
                                {
                                    int qx = x + dx, qy = y + dy, qz = z + dz;
                                    if (qx < 0 || qy < 0 || qz < 0 || qx >= nx || qy >= ny || qz >= nz) continue;
                                    int q = qx + nx * (qy + ny * qz);
                                    if (inside[q]) continue;
                                    float k = 1f / (Mathf.Abs(dx) + Mathf.Abs(dy) + Mathf.Abs(dz));
                                    w += k; a += sky[q] * k; b += suns[0][q] * k; c += suns[1][q] * k; e += suns[2][q] * k;
                                }
                        if (w <= 0f) continue;
                        sky[i] = a / w; suns[0][i] = b / w; suns[1][i] = c / w; suns[2][i] = e / w;
                        still[i] = false;
                    }
            inside = still;
        }
        Object.DestroyImmediate(crowns);
        var pixels = new Color32[count];
        byte B(float v) => (byte)Mathf.Clamp(Mathf.RoundToInt(v * 255f), 0, 255);
        for (int i = 0; i < count; i++) pixels[i] = inside[i] ? new Color32(20, 0, 0, 0) : new Color32(B(sky[i]), B(suns[0][i]), B(suns[1][i]), B(suns[2][i]));
        var texture = new Texture3D(nx, ny, nz, TextureFormat.RGBA32, true) { name = $"Light_{map.name}", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Trilinear };
        texture.SetPixels32(pixels);
        texture.Apply(true, false);
        AssetSetup.Folder("Assets/Generated/Light");
        string path = $"Assets/Generated/Light/{map.name}.asset";
        AssetDatabase.DeleteAsset(path);
        AssetDatabase.CreateAsset(texture, path);
        // no second copy kept in the phone's memory
        var so = new SerializedObject(texture);
        var readable = so.FindProperty("m_IsReadable");
        if (readable != null) { readable.boolValue = false; so.ApplyModifiedPropertiesWithoutUndo(); }
        map.Light = texture;
        map.LightMin = min;
        map.LightSize = size;
        Crowns.Clear();
        Debug.Log($"[Map] light of {map.name}: {nx} x {ny} x {nz} points of {cell:0.0#} m, mean sky {sky.Average():0.00}, sun {suns[0].Average():0.00} / {suns[1].Average():0.00} / {suns[2].Average():0.00}, {watch.ElapsedMilliseconds / 1000f:0.0} s");
    }
}
