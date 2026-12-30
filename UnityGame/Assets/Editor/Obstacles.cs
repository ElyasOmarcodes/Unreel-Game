using UA;
using UnityEngine;

/// <summary>
/// Cover pieces of different kinds that make the open parts of the maps more interesting to fight in:
/// sandbag walls and bunkers, burned out cars, concrete pipes, anti-tank hedgehogs, crate stacks and
/// low concrete blocks. All of them use real PBR textures and have colliders.
/// </summary>
public static class Obstacles
{
    private static Material Sandbag => Mats.Pbr("Sandbag", "Concrete042A", new Color(0.90f, 0.80f, 0.60f), 0.25f);
    private static Material Rust => Mats.Pbr("RustPlates", "RustyMetal02", new Color(0.95f, 0.85f, 0.78f), 0.35f, 0.35f);
    private static Material Burned => Mats.Pbr("Burned", "RustyMetal02", new Color(0.4f, 0.35f, 0.32f), 0.3f, 0.3f);
    private static Material Soot => AssetSetup.Solid("Wreck_Soot", new Color(0.05f, 0.045f, 0.04f), 0.15f, 0f);
    private static Material Concrete => Mats.Pbr("Concrete", "Concrete034", Color.white, 0.6f);
    private static Material Steel => Mats.Pbr("HedgehogSteel", "Metal032", new Color(0.35f, 0.36f, 0.37f), 0.7f);
    private static Material Crate => Mats.Pbr("Wood", "Wood049", new Color(0.85f, 0.75f, 0.6f), 0.5f);

    private static GameObject Box(string name, Transform parent, Vector3 localPos, Vector3 size, Material m, float tex, float localYaw = 0f, bool collider = true, float round = 0f)
        => round > 0f
            ? MeshGen.RoundBox(name, parent.TransformPoint(localPos), size, round, m, tex, parent, parent.eulerAngles.y + localYaw, collider)
            : MeshGen.TexBox(name, parent.TransformPoint(localPos), size, m, tex, parent, parent.eulerAngles.y + localYaw, collider);

    private static Transform Root(Transform parent, string name, Vector3 pos, float yaw)
    {
        var t = new GameObject(name).transform;
        t.SetParent(parent, false);
        t.SetPositionAndRotation(pos, Quaternion.Euler(0, yaw, 0));
        return t;
    }

    /// <summary>Straight wall of sandbags, three rows staggered like brickwork (about 1.1 m high).</summary>
    public static void SandbagWall(Transform parent, Vector3 pos, float yaw, float length)
    {
        var t = Root(parent, "Sandbags", pos, yaw);
        const float bag = 0.6f, h = 0.2f;
        for (int row = 0; row < 5; row++)
        {
            float shift = row % 2 == 0 ? 0f : bag / 2f;
            int count = Mathf.FloorToInt((length - shift) / bag);
            for (int i = 0; i < count; i++)
            {
                float x = -length / 2f + shift + bag * (i + 0.5f);
                Box("Bag", t, new Vector3(x, row * h + h / 2f, 0), new Vector3(bag * 0.96f, h * 0.95f, 0.42f - row * 0.03f), Sandbag, 0.6f, (i * 7 % 5 - 2) * 1.5f, false, 0.075f);
            }
        }
        // one collider for the whole wall
        var c = new GameObject("SandbagCollider");
        c.transform.SetParent(t, false);
        c.transform.localPosition = new Vector3(0, 0.5f, 0);
        c.AddComponent<BoxCollider>().size = new Vector3(length, 1f, 0.42f);
    }

    /// <summary>U shaped sandbag position open to the back.</summary>
    public static void SandbagBunker(Transform parent, Vector3 pos, float yaw)
    {
        var t = Root(parent, "SandbagBunker", pos, yaw);
        SandbagWall(t, t.TransformPoint(new Vector3(0, 0, 1.4f)), yaw, 3.6f);
        SandbagWall(t, t.TransformPoint(new Vector3(-1.6f, 0, 0.2f)), yaw + 90f, 2.2f);
        SandbagWall(t, t.TransformPoint(new Vector3(1.6f, 0, 0.2f)), yaw + 90f, 2.2f);
    }

    /// <summary>
    /// A burnt-out car sunk on its rims: a rounded body of rusted, scorched sheet, the bonnet buckled
    /// open, the cabin's glass gone between its pillars, the seats burnt to their frames, bumpers and
    /// rims of bare rust. The body and roof stop bullets; the empty windows do not.
    /// </summary>
    public static void CarWreck(Transform parent, Vector3 pos, float yaw)
    {
        var t = Root(parent, "CarWreck", pos, yaw);
        t.rotation = Quaternion.Euler(2f * Mathf.Sin(pos.x * 1.7f + pos.z), yaw, 3f * Mathf.Sin(pos.z * 1.3f - pos.x));
        Box("Body", t, new Vector3(0, 0.56f, 0), new Vector3(1.78f, 0.6f, 4.3f), Burned, 1.2f, 0f, true, 0.14f);
        Box("Sill", t, new Vector3(0, 0.3f, 0), new Vector3(1.7f, 0.12f, 3.4f), Soot, 1f, 0f, false);
        // the bonnet, buckled up at its front edge; the boot lid
        var bonnet = Box("Bonnet", t, new Vector3(0, 0.92f, 1.5f), new Vector3(1.62f, 0.05f, 1.15f), Rust, 1f, 0f, false);
        bonnet.transform.rotation = t.rotation * Quaternion.Euler(-9f, 3f, 2f);
        Box("Boot", t, new Vector3(0, 0.89f, -1.72f), new Vector3(1.62f, 0.05f, 0.8f), Burned, 1f, 0f, false);
        // the cabin: pillars, the roof, the empty windows; the seats' frames inside
        foreach (float x in new[] { -0.74f, 0.74f })
        {
            var a = Box("PillarA", t, new Vector3(x, 1.12f, 0.62f), new Vector3(0.08f, 0.56f, 0.08f), Burned, 1f, 0f, false);
            a.transform.rotation = t.rotation * Quaternion.Euler(-32f, 0, 0);
            Box("PillarB", t, new Vector3(x, 1.12f, -0.25f), new Vector3(0.08f, 0.5f, 0.1f), Burned, 1f, 0f, false);
            var c = Box("PillarC", t, new Vector3(x, 1.1f, -1.05f), new Vector3(0.08f, 0.52f, 0.14f), Burned, 1f, 0f, false);
            c.transform.rotation = t.rotation * Quaternion.Euler(28f, 0, 0);
        }
        Box("Roof", t, new Vector3(0, 1.4f, -0.22f), new Vector3(1.48f, 0.06f, 1.55f), Burned, 1.2f, 0f, true, 0.02f);
        Box("Dash", t, new Vector3(0, 0.95f, 0.55f), new Vector3(1.5f, 0.18f, 0.3f), Soot, 1f, 0f, false);
        foreach (float z in new[] { 0.05f, -0.75f })
        {
            Box("SeatFrame", t, new Vector3(0, 0.9f, z), new Vector3(1.3f, 0.06f, 0.5f), Rust, 1f, 0f, false);
            Box("SeatBack", t, new Vector3(0, 1.12f, z - 0.25f), new Vector3(1.3f, 0.45f, 0.05f), Soot, 1f, 0f, false);
        }
        Box("BumperFront", t, new Vector3(0, 0.42f, 2.17f), new Vector3(1.74f, 0.16f, 0.12f), Rust, 1f, 0f, false);
        Box("BumperBack", t, new Vector3(0, 0.44f, -2.17f), new Vector3(1.74f, 0.16f, 0.12f), Rust, 1f, 0f, false);
        foreach (float x in new[] { -0.55f, 0.55f })
        {
            Box("Lamp", t, new Vector3(x, 0.66f, 2.16f), new Vector3(0.36f, 0.14f, 0.04f), Soot, 1f, 0f, false);
            Box("TailLamp", t, new Vector3(x + Mathf.Sign(x) * 0.15f, 0.68f, -2.16f), new Vector3(0.24f, 0.12f, 0.04f), Soot, 1f, 0f, false);
        }
        // the wheel arches black with soot, the rims down on the ground
        foreach (var (x, z) in new[] { (0.85f, 1.35f), (-0.85f, 1.35f), (0.85f, -1.35f), (-0.85f, -1.35f) })
        {
            Box("Arch", t, new Vector3(x, 0.42f, z), new Vector3(0.06f, 0.5f, 0.78f), Soot, 1f, 0f, false);
            var rim = MeshGen.Object("Rim", MeshGen.Cylinder(0.24f, 0.18f, 1f, 14), Rust, t, t.TransformPoint(new Vector3(x - Mathf.Sign(x) * 0.12f, 0.22f, z)));
            rim.transform.rotation = t.rotation * Quaternion.Euler(0, 0, 90);
        }
    }

    /// <summary>Two big concrete pipes lying side by side (players can hide in and behind them).</summary>
    public static void Pipes(Transform parent, Vector3 pos, float yaw)
    {
        var t = Root(parent, "ConcretePipes", pos, yaw);
        foreach (float x in new[] { -0.85f, 0.85f })
        {
            var go = MeshGen.Object("Pipe", MeshGen.Cylinder(0.8f, 3.2f, 2f, 24), Concrete, t, t.TransformPoint(new Vector3(x, 0.8f, -1.6f)));
            go.transform.rotation = t.rotation * Quaternion.Euler(90, 0, 0);
            var col = go.AddComponent<CapsuleCollider>();
            col.direction = 1;
            col.radius = 0.8f;
            col.height = 3.2f;
            col.center = new Vector3(0, 1.6f, 0);
        }
        Box("Chock", t, new Vector3(0, 0.12f, -1.2f), new Vector3(3.4f, 0.24f, 0.25f), Crate, 1f);
        Box("Chock", t, new Vector3(0, 0.12f, 1.2f), new Vector3(3.4f, 0.24f, 0.25f), Crate, 1f);
    }

    /// <summary>Czech hedgehog: three crossed steel beams.</summary>
    public static void Hedgehog(Transform parent, Vector3 pos, float yaw)
    {
        var t = Root(parent, "Hedgehog", pos, yaw);
        Box("Beam", t, new Vector3(0, 0.7f, 0), new Vector3(0.14f, 2f, 0.14f), Steel, 1f, 0f, false).transform.localRotation = Quaternion.Euler(0, 0, 55);
        Box("Beam", t, new Vector3(0, 0.7f, 0), new Vector3(0.14f, 2f, 0.14f), Steel, 1f, 0f, false).transform.localRotation = Quaternion.Euler(0, 0, -55);
        Box("Beam", t, new Vector3(0, 0.7f, 0), new Vector3(0.14f, 2f, 0.14f), Steel, 1f, 0f, false).transform.localRotation = Quaternion.Euler(55, 0, 0);
        var c = new GameObject("HedgehogCollider");
        c.transform.SetParent(t, false);
        c.transform.localPosition = new Vector3(0, 0.6f, 0);
        c.AddComponent<BoxCollider>().size = new Vector3(1.4f, 1.2f, 1.4f);
    }

    /// <summary>
    /// Wooden crates stacked two or three high, with a step to climb on: the CityLord crates (its own
    /// wooden box texture), or plain boxes where those are missing.
    /// </summary>
    public static void CrateStack(Transform parent, Vector3 pos, float yaw, System.Random rng)
    {
        var t = Root(parent, "CrateStack", pos, yaw);
        float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
        var big = CityLordBuilder.Kit("Wooden_box_v1_LD2");
        var cube = CityLordBuilder.Kit("Wooden_box_v1_LD2square");
        if (big != null && cube != null)
        {
            float h = big.Bounds.size.y, c = cube.Bounds.size.y;
            CityLordBuilder.Place("Wooden_box_v1_LD2", t, t.TransformPoint(Vector3.zero), yaw);
            CityLordBuilder.Place("Wooden_box_v1_LD2square", t, t.TransformPoint(new Vector3(0.05f, h, R(-0.4f, 0.4f))), yaw + R(-12f, 12f));
            CityLordBuilder.Place("Wooden_box_v1_LD2square", t, t.TransformPoint(new Vector3(1.05f, 0, 0.2f)), yaw + R(-8f, 8f));
            if (rng.NextDouble() < 0.6) CityLordBuilder.Place("Wooden_box_v1_LD2square", t, t.TransformPoint(new Vector3(0.05f, h + c, 0f)), yaw + R(-15f, 15f));
            if (rng.NextDouble() < 0.5) CityLordBuilder.Place("Wooden_box_v1_LD2", t, t.TransformPoint(new Vector3(-1.2f, 0, -0.1f)), yaw + 90f + R(-6f, 6f));
            return;
        }
        Box("Crate", t, new Vector3(0, 0.6f, 0), Vector3.one * 1.2f, Crate, 1.2f);
        Box("Crate", t, new Vector3(1.25f, 0.5f, 0.1f), Vector3.one * 1f, Crate, 1.2f, 6f);
        Box("Crate", t, new Vector3(0.2f, 1.75f, 0.05f), Vector3.one * 1.1f, Crate, 1.2f, (float)rng.NextDouble() * 20f - 10f);
        if (rng.NextDouble() < 0.5) Box("Crate", t, new Vector3(-1.05f, 0.4f, -0.1f), Vector3.one * 0.8f, Crate, 1.2f, 15f);
    }

    /// <summary>A row of low concrete blocks with gaps to shoot through.</summary>
    public static void Blocks(Transform parent, Vector3 pos, float yaw, int count)
    {
        var t = Root(parent, "ConcreteBlocks", pos, yaw);
        for (int i = 0; i < count; i++)
            Box("Block", t, new Vector3((i - (count - 1) / 2f) * 1.9f, 0.45f, 0), new Vector3(1.5f, 0.9f, 0.9f), Concrete, 1.5f, i % 2 == 0 ? 0f : 4f, true, 0.06f);
    }

    /// <summary>
    /// The CityLord ammunition box (its own model, green paint and stencils). Players standing next to
    /// it can refill their ammunition and grenades.
    /// </summary>
    public static void AmmoCrate(Transform parent, Vector3 pos, float yaw)
    {
        var t = Root(parent, "AmmoCrate", pos, yaw);
        if (CityLordBuilder.Place("AmmoBox", t, pos, yaw) == null)
        {
            var olive = Mats.Pbr("AmmoOlive", "Wood049", new Color(0.36f, 0.42f, 0.26f), 0.4f);
            Box("Crate", t, new Vector3(0, 0.35f, 0), new Vector3(1.2f, 0.7f, 0.7f), olive, 0.8f);
        }
        t.gameObject.AddComponent<AmmoBox>();
    }

    /// <summary>
    /// The ammunition of the maps made here: a long olive chest with its lid leant open, belts and magazines of brass
    /// in it, a second chest shut beside it with steel cans on top. Refills like the other ammunition crate.
    /// </summary>
    public static void AmmoChest(Transform parent, Vector3 pos, float yaw)
    {
        var t = Root(parent, "AmmoCrate", pos, yaw);
        var olive = Mats.Pbr("AmmoOlive", "Wood049", new Color(0.52f, 0.56f, 0.34f), 0.6f);
        var iron = AssetSetup.Solid("Ammo_Iron", new Color(0.13f, 0.13f, 0.12f), 0.45f, 0.5f);
        var brass = AssetSetup.Solid("Ammo_Brass", new Color(0.72f, 0.50f, 0.20f), 0.62f, 0.85f);
        var can = AssetSetup.Solid("Ammo_Can", new Color(0.20f, 0.23f, 0.13f), 0.35f, 0.25f);
        var yellow = AssetSetup.Solid("Ammo_Mark", new Color(0.78f, 0.62f, 0.16f), 0.2f, 0f);

        void Chest(Vector3 at, float turn, bool open)
        {
            var b = Root(t, "Chest", t.TransformPoint(at), yaw + turn);
            const float w = 1.05f, h = 0.36f, d = 0.46f, board = 0.03f;
            Box("Floor", b, new Vector3(0, 0.05f, 0), new Vector3(w, 0.04f, d), olive, 0.9f, 0f, false);
            foreach (float s in new[] { -1f, 1f })
            {
                Box("Side", b, new Vector3(0, h / 2f + 0.03f, s * (d - board) / 2f), new Vector3(w, h, board), olive, 0.9f, 0f, false);
                Box("End", b, new Vector3(s * (w - board) / 2f, h / 2f + 0.03f, 0), new Vector3(board, h, d - board * 2f), olive, 0.9f, 0f, false);
                Box("Batten", b, new Vector3(s * w * 0.32f, h / 2f + 0.03f, 0), new Vector3(0.07f, h + 0.004f, d + 0.035f), olive, 0.5f, 0f, false);
                Box("Runner", b, new Vector3(s * w * 0.32f, 0.016f, 0), new Vector3(0.08f, 0.032f, d), olive, 0.5f, 0f, false);
                Box("Grip", b, new Vector3(s * (w / 2f + 0.022f), h * 0.66f, 0), new Vector3(0.035f, 0.035f, 0.20f), iron, 1f, 0f, false);
                Box("Clasp", b, new Vector3(s * w * 0.20f, h * 0.88f, -d / 2f - 0.012f), new Vector3(0.05f, 0.10f, 0.02f), iron, 1f, 0f, false);
            }
            Box("Mark", b, new Vector3(0, h * 0.52f, -d / 2f - 0.002f), new Vector3(w * 0.30f, 0.035f, 0.004f), yellow, 1f, 0f, false);
            var lid = Box("Lid", b, new Vector3(0, h + 0.05f, 0), new Vector3(w + 0.02f, 0.035f, d + 0.03f), olive, 0.9f, 0f, false).transform;
            if (open)
            {
                lid.localPosition = new Vector3(0, h * 0.86f, d / 2f + 0.14f);
                lid.localRotation = Quaternion.Euler(-68f, 0f, 0f);
                for (int i = 0; i < 9; i++)
                    for (int k = 0; k < 2; k++)
                        Box("Rounds", b, new Vector3(-0.42f + i * 0.105f, h - 0.055f - (i * 5 % 3) * 0.012f, -0.10f + k * 0.20f), new Vector3(0.075f, 0.05f, 0.17f), (i + k) % 4 == 0 ? iron : brass, 1f, (i * 7 % 5 - 2) * 2f, false, 0.018f);
            }
        }
        Chest(new Vector3(-0.05f, 0f, -0.30f), 0f, true);
        Chest(new Vector3(0.10f, 0f, 0.46f), 6f, false);
        for (int i = 0; i < 2; i++)
        {
            var at = new Vector3(-0.18f + i * 0.40f, 0.415f, 0.45f);
            Box("Can", t, at + Vector3.up * 0.10f, new Vector3(0.30f, 0.19f, 0.16f), can, 1f, 6f + i * 17f, false, 0.02f);
            Box("CanGrip", t, at + Vector3.up * 0.212f, new Vector3(0.15f, 0.018f, 0.03f), iron, 1f, 6f + i * 17f, false);
        }
        var body = t.gameObject.AddComponent<BoxCollider>();
        body.center = new Vector3(0f, 0.22f, 0.08f);
        body.size = new Vector3(1.15f, 0.44f, 1.25f);
        t.gameObject.AddComponent<AmmoBox>();
    }

    /// <summary>One random obstacle of any kind.</summary>
    public static void Random(Transform parent, Vector3 pos, float yaw, System.Random rng)
    {
        switch (rng.Next(6))
        {
            case 0: SandbagBunker(parent, pos, yaw); break;
            case 1: CarWreck(parent, pos, yaw); break;
            case 2: Pipes(parent, pos, yaw); break;
            case 3: Hedgehog(parent, pos, yaw); Hedgehog(parent, pos + Quaternion.Euler(0, yaw, 0) * new Vector3(2.2f, 0, 0.4f), yaw + 30f); break;
            case 4: CrateStack(parent, pos, yaw, rng); break;
            default: Blocks(parent, pos, yaw, 3); break;
        }
    }
}
