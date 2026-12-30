using UnityEditor;
using UnityEngine;

/// <summary>Import settings for the downloaded CC0 assets and our sounds, applied on their first import.</summary>
public class ImportRules : AssetPostprocessor
{
    // bump to re-import everything with changed rules (Library caches keep old imports otherwise)
    public override uint GetVersion() => 9;

    // the pictures of the maps that lose nothing one could see in the coarser 8x8 blocks (measured against the originals:
    // 38 dB and better; so do the far mountains, 37 dB and better); every other one keeps the 6x6 blocks
    private static readonly System.Collections.Generic.HashSet<string> Smooth = new() { "City_ground", "Village_ground", "Zahra_ground", "Marble", "Lime", "Snow", "Awning", "Props" };

    /// <summary>The blocks of a character's colours: the camouflages with a fine print need the smaller ones (40 dB and better for all).</summary>
    public static TextureImporterFormat SkinBlocks(string path) => path.Contains("/Army/") || path.Contains("/Rifleman/") ? TextureImporterFormat.ASTC_5x5 : TextureImporterFormat.ASTC_6x6;

    private void OnPreprocessModel()
    {
        var importer = (ModelImporter)assetImporter;
        if (assetPath.Contains("ThirdParty/City/"))
        {
            importer.addCollider = true;
            importer.isReadable = false;
            importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importCameras = false;
            importer.importLights = false;
            importer.meshCompression = ModelImporterMeshCompression.Medium;
            importer.importBlendShapes = false;
        }
        else if (assetPath.Contains("ThirdParty/Props/") || assetPath.Contains("ThirdParty/Guns/") || assetPath.Contains("Assets/Weapons/") || assetPath.Contains("ThirdParty/Nature/") || assetPath.Contains("ThirdParty/Cars/"))
        {
            importer.addCollider = false;
            importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importCameras = false;
            importer.importLights = false;
            importer.isReadable = assetPath.Contains("ThirdParty/Guns/") || assetPath.Contains("Assets/Weapons/");   // gun meshes get new texture coordinates
            importer.meshCompression = ModelImporterMeshCompression.Medium;
        }
        else if (assetPath.Contains("ThirdParty/UBC/"))
        {
            // realistic base characters and their hair: same skeleton as the animation library
            importer.animationType = ModelImporterAnimationType.Generic;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            importer.importAnimation = false;
            importer.importCameras = false;
            importer.importLights = false;
            importer.isReadable = true;   // the clothes are built from the body mesh
            importer.meshCompression = ModelImporterMeshCompression.Low;
        }
        else if (assetPath.Contains("ThirdParty/UAL/"))
        {
            importer.animationType = ModelImporterAnimationType.Generic;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            importer.importAnimation = true;
            importer.importCameras = false;
            importer.importLights = false;
            importer.isReadable = true;   // the clothes are built from the body mesh
            importer.meshCompression = ModelImporterMeshCompression.Low;
            importer.animationCompression = ModelImporterAnimationCompression.Optimal;
        }
    }

    private void OnPreprocessTexture()
    {
        if (assetPath.Contains("Resources/Sky/"))
        {
            // the skies: one big picture each, no smaller copies (always seen at the same size)
            var sky = (TextureImporter)assetImporter;
            sky.maxTextureSize = 4096;
            sky.mipmapEnabled = false;
            sky.wrapModeU = TextureWrapMode.Repeat;
            sky.wrapModeV = TextureWrapMode.Clamp;
            sky.anisoLevel = 0;
            var phoneSky = sky.GetPlatformTextureSettings("Android");
            phoneSky.overridden = true;
            phoneSky.maxTextureSize = 4096;
            phoneSky.format = TextureImporterFormat.ASTC_8x8;
            phoneSky.compressionQuality = 100;
            sky.SetPlatformTextureSettings(phoneSky);
            return;
        }
        if (assetPath.Contains("Resources/Effects/"))
        {
            // sheets of an explosion's pictures: colour premultiplied, so the alpha is left as it is
            var sheet = (TextureImporter)assetImporter;
            bool big = assetPath.Contains("Blast") || assetPath.Contains("DustBurst") || assetPath.Contains("Flame");
            sheet.maxTextureSize = big ? 2048 : 1024;
            sheet.mipmapEnabled = true;
            sheet.wrapMode = TextureWrapMode.Clamp;
            sheet.alphaIsTransparency = !big;
            var phoneSheet = sheet.GetPlatformTextureSettings("Android");
            phoneSheet.overridden = true;
            phoneSheet.maxTextureSize = sheet.maxTextureSize;
            phoneSheet.format = TextureImporterFormat.ASTC_6x6;
            phoneSheet.compressionQuality = 80;
            sheet.SetPlatformTextureSettings(phoneSheet);
            return;
        }
        if (assetPath.Contains("Resources/Icons/"))
        {
            var icon = (TextureImporter)assetImporter;
            icon.alphaIsTransparency = true;
            icon.mipmapEnabled = true;
            icon.textureCompression = TextureImporterCompression.Uncompressed;
            icon.wrapMode = TextureWrapMode.Clamp;
            return;
        }
        if (assetPath.Contains("Generated/Maps/"))
        {
            // the pictures of the maps made by Tools/maps (brought in by MapImporter): walls and ground repeat and are
            // seen at a slant; relief smaller; the big picture of the ground and the sheets do not repeat
            var map = (TextureImporter)assetImporter;
            string name = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            bool relief = name.EndsWith("_n"), leafy = name == "Leaves" || name == "Blooms", sheet = leafy || name.StartsWith("Props"), ground = name.EndsWith("_ground") || name.EndsWith("_country"), grey = name == "Crowns" || name == "Cliff" || name == "Slopes";
            map.maxTextureSize = 2048;
            map.mipmapEnabled = true;
            map.anisoLevel = sheet ? 1 : relief ? 2 : 6;
            map.wrapMode = sheet || ground ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
            if (relief) map.textureType = TextureImporterType.NormalMap;
            if (grey) map.sRGBTexture = false;                          // (how much lighter or darker, not a colour)
            if (leafy)
            {
                map.alphaIsTransparency = true;
                map.mipMapsPreserveCoverage = true;
                map.alphaTestReferenceValue = 0.42f;
            }
            var phone = map.GetPlatformTextureSettings("Android");
            phone.overridden = true;
            phone.maxTextureSize = name.StartsWith("Props_n") ? 1024 : relief ? 512 : 2048;
            phone.format = grey || Smooth.Contains(name) || name.EndsWith("_country") || relief && !sheet && !name.StartsWith("Props") ? TextureImporterFormat.ASTC_8x8 : TextureImporterFormat.ASTC_6x6;
            phone.compressionQuality = 60;
            map.SetPlatformTextureSettings(phone);
            return;
        }
        if (assetPath.Contains("Textures/Extra/"))
        {
            // the textures kept in the project: 512 px at most, small ASTC blocks on phones
            var extra = (TextureImporter)assetImporter;
            string name = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            extra.maxTextureSize = 512;
            extra.mipmapEnabled = true;
            extra.anisoLevel = 2;
            if (name.EndsWith("_Normal")) extra.textureType = TextureImporterType.NormalMap;
            if (name.Contains("Sky")) { extra.wrapModeU = TextureWrapMode.Repeat; extra.wrapModeV = TextureWrapMode.Clamp; }
            var phone = extra.GetPlatformTextureSettings("Android");
            phone.overridden = true;
            phone.maxTextureSize = 512;
            phone.format = name.EndsWith("_Normal") ? TextureImporterFormat.ASTC_8x8 : TextureImporterFormat.ASTC_6x6;
            phone.compressionQuality = 50;
            extra.SetPlatformTextureSettings(phone);
            return;
        }
        if (assetPath.Contains("Textures/Koy/"))
        {
            // the hill village (Poly Haven, CC0): colour at 1024 px, normal maps at 512; the trees are
            // pictures with alpha (impostor atlases): cut out, the alpha kept in the mip maps
            var koy = (TextureImporter)assetImporter;
            string name = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            bool normal = name.EndsWith("_Normal"), atlas = name.EndsWith("_Atlas");
            koy.maxTextureSize = 1024;
            koy.mipmapEnabled = true;
            koy.anisoLevel = atlas ? 1 : 3;
            if (normal) koy.textureType = TextureImporterType.NormalMap;
            if (atlas)
            {
                koy.alphaIsTransparency = true;
                koy.mipMapsPreserveCoverage = true;
                koy.alphaTestReferenceValue = 0.45f;
                koy.wrapMode = TextureWrapMode.Clamp;
            }
            var phone = koy.GetPlatformTextureSettings("Android");
            phone.overridden = true;
            phone.maxTextureSize = normal ? 512 : 1024;
            phone.format = atlas ? TextureImporterFormat.ASTC_6x6 : TextureImporterFormat.ASTC_8x8;
            phone.compressionQuality = 80;
            koy.SetPlatformTextureSettings(phone);
            return;
        }
        if (!assetPath.Contains("ThirdParty/") && !assetPath.Contains("Assets/Weapons/") && !assetPath.Contains("Assets/Characters/")) return;
        var importer = (TextureImporter)assetImporter;
        string file = System.IO.Path.GetFileNameWithoutExtension(assetPath);
        importer.maxTextureSize = 1024;
        importer.mipmapEnabled = true;
        importer.anisoLevel = 2;
        if (file.EndsWith("_Normal"))
        {
            importer.textureType = TextureImporterType.NormalMap;
        }
        else if (file.EndsWith("_MS"))
        {
            importer.sRGBTexture = false;
        }
        else if (assetPath.Contains("ThirdParty/Nature/") && (file.StartsWith("Leaves") || file.StartsWith("Leaf") || file.StartsWith("Grass") || file.StartsWith("Flowers")))
        {
            // leaf cards: alpha-tested, keep the alpha in the mip maps
            importer.alphaIsTransparency = true;
            importer.mipMapsPreserveCoverage = true;
            importer.alphaTestReferenceValue = 0.45f;
        }
        var android = importer.GetPlatformTextureSettings("Android");
        android.overridden = true;
        if (assetPath.Contains("Assets/Characters/Team1/"))
        {
            // TEAM 1's whole outfit on one atlas (Tools/team1): the cloth's weave needs the 2048 colour; its
            // normals stay at 1024 with coarse blocks
            bool normal = file.EndsWith("_Normal");
            importer.maxTextureSize = normal ? 1024 : 2048;
            importer.anisoLevel = 4;
            android.maxTextureSize = normal ? 1024 : 2048;
            android.format = TextureImporterFormat.ASTC_8x8;
            android.compressionQuality = 100;
            importer.SetPlatformTextureSettings(android);
            return;
        }
        // interiors and the village ground and mud are seen up close only in small patches: half size
        bool small = file.Contains("interior") || file.Contains("Ornaments") || file.StartsWith("Clay") || file.StartsWith("Ground1") || file.StartsWith("Gravel") || file.StartsWith("Rock0");
        // the guns are small on the screen: half size too
        small |= assetPath.Contains("Assets/Weapons/");
        android.maxTextureSize = small ? 512 : 1024;
        // colour keeps the finer 6x6 blocks; normal and roughness maps can be coarser (smaller APK)
        android.format = file.EndsWith("_Normal") || file.EndsWith("_MS") ? TextureImporterFormat.ASTC_8x8 : TextureImporterFormat.ASTC_6x6;
        // the maps' own textures (walls, ground, roofs, trees) are seen big and soft on a phone: the coarse blocks
        // there too (a much smaller APK); the guns keep the finer ones
        if (assetPath.Contains("ThirdParty/")) android.format = TextureImporterFormat.ASTC_8x8;
        android.compressionQuality = 50;
        if (assetPath.Contains("Assets/Characters/") && !file.EndsWith("_Normal"))
        {
            // the characters' faces are small on their 1024 texture: the best search, sharper mip maps, and
            // never halved by the low quality setting
            importer.anisoLevel = 4;
            importer.mipMapBias = -0.3f;
            importer.ignoreMipmapLimit = true;
            android.format = SkinBlocks(assetPath);
            android.compressionQuality = 100;
        }
        importer.SetPlatformTextureSettings(android);
    }

    private void OnPreprocessAudio()
    {
        var importer = (AudioImporter)assetImporter;
        bool music = assetPath.Contains("/music_");
        importer.forceToMono = !music;   // the music keeps its stereo
        var settings = importer.defaultSampleSettings;
        // the sounds ready to play at once; the two minutes of music stay compressed in memory (2 MB, not 23)
        settings.loadType = music ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
        settings.compressionFormat = AudioCompressionFormat.Vorbis;
        settings.quality = music ? 0.6f : 0.5f;
        importer.defaultSampleSettings = settings;
    }
}
