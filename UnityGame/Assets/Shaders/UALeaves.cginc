// Light through leaves: soft on the shaded side (a crown is not a wall), glowing where the sun stands behind
// them; the sky light and the far shadows from the map's light volume (UACore).
#ifndef UA_LEAVES_INCLUDED
#define UA_LEAVES_INCLUDED
#include "UACore.cginc"

half _Wrap, _Through;
half4 _UAWind;      // direction x, z; strength; gustiness

inline void LightingUALeaf_GI(SurfaceOutputStandard s, UnityGIInput data, inout UnityGI gi)
{
    UALit l = UASample(data.worldPos, half3(0, 0.6h, 0));
    data.atten = UASun(data.atten, l.sun, data.worldPos);
    s.Occlusion *= lerp(1.0h, l.sky, 0.7h);
    gi = UnityGlobalIllumination(data, s.Occlusion, s.Normal);
    gi.indirect.diffuse += l.bounce * 0.7h;
}

inline half4 LightingUALeaf(SurfaceOutputStandard s, half3 viewDir, UnityGI gi)
{
    half ndl = dot(s.Normal, gi.light.dir);
    half diff = saturate((ndl + _Wrap) / (1.0h + _Wrap));
    half behind = saturate(dot(viewDir, -gi.light.dir));
    half3 through = s.Albedo * half3(1.10h, 1.10h, 0.60h) * (_Through * (0.35h + behind * behind * 1.4h));
    half4 c;
    c.rgb = s.Albedo * (gi.light.color * diff + gi.indirect.diffuse) + through * gi.light.color * s.Occlusion;
    c.a = s.Alpha;
    return c;
}

// the wind at a place: a slow sway and a quick flutter, amount = how far this point may move (m)
float3 UASway(float3 world, float amount)
{
    float t = _Time.y;
    float gust = 0.6 + 0.4 * sin(t * 0.7 + world.x * 0.05 + world.z * 0.04);
    float sway = sin(t * 1.3 + world.x * 0.21 + world.z * 0.17) * gust;
    float flutter = sin(t * 5.1 + dot(world, float3(1.7, 2.3, 1.1))) * 0.35 * _UAWind.w;
    return float3(_UAWind.x, 0, _UAWind.y) * ((sway + 0.45 + flutter) * amount * _UAWind.z) + float3(0, flutter * amount * 0.4 * _UAWind.z, 0);
}
#endif
