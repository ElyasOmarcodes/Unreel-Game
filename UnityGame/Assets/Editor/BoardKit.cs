using System.Collections.Generic;
using System.Linq;
using UA;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

/// <summary>The boards with writing that stand in every map: an Arabic line over an English one, on two posts.</summary>
public static class BoardKit
{
    private static Font font;

    /// <summary>Width of a letter of the UA font in ems (Arabic forms 0.6, capitals 0.69, small letters 0.58).</summary>
    private static float Advance(char c) => c == ' ' ? 0.3f : Rtl.IsRtl(c) ? 0.6f : char.IsUpper(c) ? 0.69f : char.IsDigit(c) ? 0.6f : char.IsLower(c) ? 0.58f : 0.38f;

    /// <summary>Words of a text in lines no wider than 'width' ems (Arabic is wrapped before it is shaped).</summary>
    private static List<string> Wrap(string text, float width)
    {
        var lines = new List<string>();
        foreach (var para in text.Split('\n'))
        {
            var line = "";
            float used = 0f;
            foreach (var w in para.Split(' '))
            {
                float ww = w.Sum(Advance);
                if (line.Length > 0 && used + 0.3f + ww > width) { lines.Add(line); line = w; used = ww; }
                else { line = line.Length == 0 ? w : line + " " + w; used += (used > 0f ? 0.3f : 0f) + ww; }
            }
            lines.Add(line);
        }
        return lines;
    }

    /// <summary>
    /// A block of writing on the front (local -Z face) of a board: local centre, size in metres, the
    /// letters at most 'maxSize' cm and smaller until the whole text fits.
    /// </summary>
    public static void Writing(Transform board, Vector3 local, Vector2 size, string text, float maxSize, Color color, TextAnchor anchor = TextAnchor.MiddleCenter, FontStyle style = FontStyle.Normal)
    {
        // every board draws its letters at one size from the font (a small font texture, made once);
        // the canvas is scaled so the letters come out at the size that fits
        const int fs = 40;
        if (font == null) font = AssetDatabase.LoadAssetAtPath<Font>("Assets/Resources/Fonts/UAFont.ttf");
        float em = maxSize * 0.01f;   // letter size in metres
        var lines = Wrap(text, size.x / em);
        while (em > 0.02f && (lines.Count * 1.62f * em > size.y || lines.Any(l => l.Sum(Advance) * em > size.x)))
        {
            em *= 0.94f;
            lines = Wrap(text, size.x / em);
        }
        float scale = em / fs;
        float w = size.x / scale, h = size.y / scale;
        var go = new GameObject("Writing");
        go.transform.SetParent(board, false);
        go.transform.localPosition = local;
        go.transform.localScale = Vector3.one * scale;
        var canvas = go.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.WorldSpace;
        var rt = go.GetComponent<RectTransform>();
        rt.sizeDelta = new Vector2(w, h);
        var t = new GameObject("Text").AddComponent<Text>();
        t.transform.SetParent(go.transform, false);
        var trt = t.rectTransform;
        trt.anchorMin = Vector2.zero; trt.anchorMax = Vector2.one; trt.offsetMin = trt.offsetMax = Vector2.zero;
        t.font = font;
        t.fontSize = fs;
        t.fontStyle = style;
        t.color = color;
        t.alignment = anchor;
        t.supportRichText = false;
        t.raycastTarget = false;
        t.horizontalOverflow = HorizontalWrapMode.Overflow;
        t.verticalOverflow = VerticalWrapMode.Overflow;
        t.lineSpacing = 1f;
        t.text = string.Join("\n", lines.Select(Rtl.Shape));
    }

    /// <summary>
    /// A board with a frame and two lines of writing: in Al-Zahra dark wood, gilt frame and gilt writing;
    /// 'iron' makes it a plate of old white-painted iron in a dark iron frame with dark writing (the
    /// boards of the other maps). It is read from the side its local -Z points to.
    /// </summary>
    private static Transform Sign(Transform parent, Vector3 pos, float yaw, string arabic, string english, float width = 3f, float height = 1.1f, bool iron = false)
    {
        var t = Node("Sign", parent, pos, yaw);
        var frame = iron ? AssetSetup.RustyPost : AssetSetup.Solid("Z_Gold", new Color(0.85f, 0.65f, 0.25f), 0.75f, 0.85f);
        Box(t, "SignBoard", Vector3.zero, new Vector3(width, height, 0.12f), iron ? AssetSetup.WhiteIron : Mats.Pbr("Z_Signboard", "Wood049", new Color(0.35f, 0.22f, 0.14f), 0.4f), 1f, false);
        Box(t, "SignFrame", new Vector3(0, height / 2f, -0.03f), new Vector3(width + 0.1f, 0.06f, 0.1f), frame, 1f, false);
        Box(t, "SignFrame", new Vector3(0, -height / 2f, -0.03f), new Vector3(width + 0.1f, 0.06f, 0.1f), frame, 1f, false);
        foreach (float s in new[] { -1f, 1f })
            Box(t, "SignFrame", new Vector3(s * width / 2f, 0, -0.03f), new Vector3(0.06f, height, 0.1f), frame, 1f, false);
        var first = iron ? new Color(0.08f, 0.1f, 0.14f) : new Color(0.98f, 0.84f, 0.45f);
        var second = iron ? new Color(0.42f, 0.1f, 0.06f) : new Color(0.95f, 0.9f, 0.8f);
        Writing(t, new Vector3(0, height * 0.2f, -0.07f), new Vector2(width - 0.2f, height * 0.5f), arabic, height * 36f, first);
        Writing(t, new Vector3(0, -height * 0.24f, -0.07f), new Vector2(width - 0.2f, height * 0.4f), english, height * 20f, second);
        return t;
    }

    private static Transform Node(string name, Transform parent, Vector3 pos, float yaw)
    {
        var t = new GameObject(name).transform;
        t.SetParent(parent, false);
        t.SetPositionAndRotation(pos, Quaternion.Euler(0, yaw, 0));
        return t;
    }

    /// <summary>A box placed in a node's own frame (local centre, local size).</summary>
    private static void Box(Transform t, string name, Vector3 local, Vector3 size, Material m, float tex = 2f, bool collider = true)
    {
        MeshGen.TexBox(name, t.TransformPoint(local), size, m, tex, t, t.eulerAngles.y, collider);
    }

    /// <summary>A name board on two posts (read from the side 'yaw' + 180 looks to).</summary>
    public static void Stand(Transform parent, Vector3 foot, float yaw, string arabic, string english, bool iron)
    {
        var s = Node("BoardStand", parent, foot, yaw);
        foreach (float x in new[] { -1.3f, 1.3f }) Box(s, "Post", new Vector3(x, 0.9f, 0), new Vector3(0.12f, 1.8f, 0.12f), AssetSetup.RustyPost, 1f);
        Sign(s, s.TransformPoint(new Vector3(0, 1.9f, -0.1f)), yaw, arabic, english, 3f, 0.9f, iron);
    }
}
