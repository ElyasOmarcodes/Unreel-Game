using System.Collections.Generic;
using UA;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

/// <summary>
/// Builds the game: the main scene (sun, camera, sky, world, app) and one scene for each map (the port,
/// the village, the old town, Al-Zahra, CityLord and the hill village), so the game loads only the map being played. The old
/// Downtown map is kept out of the game in BackupExtra/Downtown at the top of the repository.
/// </summary>
public static class MapBuilder
{
    public const string ScenePath = "Assets/Scenes/Main.unity";

    public static void BuildScene()
    {
        AssetSetup.Folder("Assets/Scenes");
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        var sunGo = new GameObject("Sun");
        var sun = sunGo.AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.shadows = LightShadows.Soft;
        sun.shadowStrength = 0.85f;
        sun.shadowBias = 0.06f;
        sun.shadowNormalBias = 0.4f;
        sunGo.transform.rotation = Quaternion.Euler(48, -35, 0);

        var camGo = new GameObject("Main Camera");
        camGo.tag = "MainCamera";
        var cam = camGo.AddComponent<Camera>();
        cam.nearClipPlane = 0.15f;   // more depth precision far away: no flicker where slabs meet
        cam.farClipPlane = 260f;
        cam.fieldOfView = 60f;
        camGo.AddComponent<AudioListener>();
        camGo.AddComponent<CameraRig>().Cam = cam;
        camGo.transform.position = new Vector3(0, 30, -60);

        // the photographed skies (Skies chooses the picture and turns it to the sun)
        var skybox = new Material(Shader.Find("UA/Sky"));
        AssetDatabase.DeleteAsset("Assets/Generated/Sky.mat");
        AssetDatabase.CreateAsset(skybox, "Assets/Generated/Sky.mat");
        RenderSettings.skybox = skybox;
        RenderSettings.sun = sun;

        MeshGen.Reset();
        // the CityLord pieces (ammo box, wooden boxes, containers, tanks, the asphalt...) are used in every map
        CityLordBuilder.Load(true);
        // each map is built while the others are switched off so their colliders do not mix; then its light is worked
        // out (LightVolume). For a quick look only the maps asked for are built (UA_LOOK, see CiBuild).
        var makers = new (string name, System.Func<MapLayout> build)[]   // the order of MatchConfig.MapNames
        {
            ("steelcity", CityLordBuilder.Build), ("zahra", Zahra), ("village", Kalay), ("oldtown", Shahr), ("hill", HillVillageBuilder.Build),
        };
        var layouts = new MapLayout[makers.Length];
        for (int i = 0; i < makers.Length; i++)
        {
            if (!CiBuild.Wanted(makers[i].name)) { layouts[i] = Empty(makers[i].name); continue; }
            var watch = System.Diagnostics.Stopwatch.StartNew();
            LightVolume.Crowns.Clear();
            layouts[i] = makers[i].build();
            LightVolume.Bake(layouts[i], i);
            layouts[i].Root.SetActive(false);
            Debug.Log($"[Map] {makers[i].name} ready in {watch.ElapsedMilliseconds / 1000f:0.0} s");
        }

        var worldGo = new GameObject("World");
        var world = worldGo.AddComponent<World>();
        world.Sun = sun;
        world.Skybox = skybox;
        world.Layouts = layouts;

        new GameObject("App").AddComponent<App>();

        // every map into a scene of its own: the game loads only the one being played (memory)
        EditorSceneManager.SaveScene(scene, ScenePath);
        var buildScenes = new List<EditorBuildSettingsScene> { new EditorBuildSettingsScene(ScenePath, true) };
        var names = new[] { "Map_CityLord", "Map_Zahra", "Map_Village", "Map_OldTown", "Map_HillVillage" };
        for (int i = 0; i < world.Layouts.Length; i++)
        {
            var layout = world.Layouts[i];
            var go = layout.Root;
            go.SetActive(true);
            go.GetComponent<MapScene>().Layout = i;
            MeshPacker.Pack(go, names[i]);
            var mapScene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go, mapScene);
            string path = $"Assets/Scenes/{names[i]}.unity";
            EditorSceneManager.SaveScene(mapScene, path);
            EditorSceneManager.CloseScene(mapScene, true);
            layout.Root = null;
            layout.Scene = names[i];
            buildScenes.Add(new EditorBuildSettingsScene(path, true));
        }
        Debug.Log($"[Map] built {world.Layouts.Length} maps: {string.Join(", ", names)}");
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene, ScenePath);
        EditorBuildSettings.scenes = buildScenes.ToArray();
    }

    /// <summary>The Afghan village (Tools/maps/village.py).</summary>
    private static MapLayout Kalay()
    {
        float Stream(float x) => -56f + 4.5f * Mathf.Sin(x / 26f) + 2.2f * Mathf.Sin(x / 11f + 1f);
        return MapImporter.Build("Village", "VILLAGE", new[]
        {
            (-23f, 20f, new Vector3(-12f, 0, 18f), "القلعة الكبيرة", "THE GREAT QALA"), (16f, 1.5f, new Vector3(20f, 0, 8f), "السوق", "THE BAZAAR"),
            (34f, -27f, new Vector3(36f, 0, -36f), "القلعة المهدمة", "THE RUINED QALA"), (-2f, -43f, new Vector3(-6f, 0, -36f), "الجسر القديم", "THE OLD BRIDGE"),
            (-19f, -11.5f, new Vector3(-12f, 0, -9f), "الكاريز", "THE KAREZ"), (45f, 44f, new Vector3(36f, 0, 37f), "تل برج المراقبة", "THE WATCHTOWER HILL"),
            (-20f, 55f, new Vector3(-20f, 0, 50f), "البستان", "THE ORCHARD"),
        }, p => Mathf.Abs(p.z - Stream(p.x)) > 7f);
    }

    /// <summary>Shahr-e Kohna, the old city on its four terraces (Tools/maps/city.py).</summary>
    private static MapLayout Shahr()
    {
        return MapImporter.Build("City", "OLD CITY", new[]
        {
            (-1.2f, 3.2f, new Vector3(8f, 0, 0f), "السوق المسقوف", "THE COVERED BAZAAR"), (38.4f, 0.4f, new Vector3(30f, 0, 0f), "الخان", "THE CARAVANSERAI"),
            (-15f, 60.5f, new Vector3(-4f, 0, 55f), "القلعة", "THE CITADEL"), (13.6f, 44.2f, new Vector3(10f, 0, 36f), "الحديقة", "THE GARDEN"),
            (30f, -46.6f, new Vector3(33f, 0, -38f), "القناة الجافة", "THE DRY CANAL"), (-61.4f, -41.6f, new Vector3(-52f, 0, -46f), "السينما", "THE CINEMA"),
            (-43.4f, 37.6f, new Vector3(-40f, 0, 33f), "الصهريج", "THE CISTERN"),
        }, p => p.z > -48.5f || p.z < -61.5f, grain: "Paving");
    }

    /// <summary>Madinat al-Zahra at the height of its glory, the Andalusian palace city on its three terraces (Tools/maps/zahra.py).</summary>
    private static MapLayout Zahra()
    {
        return MapImporter.Build("Zahra", "AL-ZAHRA", new[]
        {
            (-5.4f, 31.9f, new Vector3(-1f, 0, 30.6f), "قصر قمارش - بهو الريحان", "COMARES PALACE - COURT OF THE MYRTLES"), (36.4f, 32.8f, new Vector3(39f, 0, 30.8f), "بهو السباع", "COURT OF THE LIONS"),
            (-10.4f, 11.2f, new Vector3(-8f, 0, 8.4f), "قاعة عبد الرحمن الناصر", "SALON RICO - HALL OF ABD AL-RAHMAN III"), (40.6f, -23.2f, new Vector3(43f, 0, -25.4f), "جنة العريف", "GENERALIFE - THE GARDEN PALACE"),
            (-42.6f, 43.9f, new Vector3(-45.4f, 0, 42f), "القصبة", "ALCAZABA - THE FORTRESS"), (-18.6f, -42.4f, new Vector3(-16f, 0, -40.4f), "برج السيدات", "THE LADIES' TOWER AND ITS POOL"),
            (-35f, -60.2f, new Vector3(-31f, 0, -61.6f), "حي البيازين", "THE WHITE QUARTER - ALBAICIN"), (28.8f, -34.2f, new Vector3(25.6f, 0, -36.2f), "القيسارية - سوق الحرير", "ALCAICERIA - THE SILK MARKET"),
            (41.8f, -57.4f, new Vector3(38.4f, 0, -59.6f), "فندق التجار", "THE MERCHANTS' COURT"), (-25.6f, -73f, new Vector3(-29.6f, 0, -70.6f), "مدينة الزهراء - سنة 325 للهجرة", "MADINAT AL-ZAHRA - FOUNDED 936 CE"),
        }, p => Mathf.Abs(p.x) < 81f && Mathf.Abs(p.z) < 81f, grain: "Paving", gilt: true);
    }

    /// <summary>A bare floor in place of a map that is left out of a quick look.</summary>
    private static MapLayout Empty(string name)
    {
        var root = new GameObject("Map_" + name);
        var floor = GameObject.CreatePrimitive(PrimitiveType.Plane);
        floor.transform.SetParent(root.transform, false);
        floor.transform.localScale = Vector3.one * 10f;
        root.AddComponent<MapScene>();
        root.SetActive(false);
        return new MapLayout { Name = name.ToUpperInvariant(), Root = root, Spawns = new[] { Vector3.zero, new Vector3(5, 0, 5) }, Waypoints = new[] { Vector3.zero, new Vector3(5, 0, 5) }, Links = new[] { new Vector2Int(0, 1) } };
    }
}
