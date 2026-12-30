// The light and the film of every surface in the game (UA/Surface, UA/Ground, UA/Layers, UA/Character, the
// trees, the water): the look of a film picture instead of a bare 3D model, at a price phones can pay.
//  - the light volume of the map (World, LightVolume.cs): for every metre of the map how much of the sky it sees
//    and whether the sun of the time of day reaches it. From it: dark rooms, alleys and corners (sky light),
//    the sun's shadows beyond the real ones (and in their place on weak phones), and the light thrown back by
//    sunlit ground and walls near by
//  - fog that thickens towards the ground and glows towards the sun
//  - the film curve and the grade of the time of day, in the material itself: no extra picture, no HDR target
#ifndef UA_CORE_INCLUDED
#define UA_CORE_INCLUDED

#include "UnityPBSLighting.cginc"

sampler3D _UALight;
float4 _UALightMin;      // the volume's corner in the world
float4 _UALightInv;      // 1 / its size
half4 _UALightPick;      // which channel (g day, b sunset, a night) holds the sun of this time of day
half4 _UALightP;         // x 1 with a volume, y metres to where the real shadows end, z 1 / the length of the change, w sky light left in the darkest corner
half4 _UABounce;         // the colour of the light thrown back by sunlit surfaces
half4 _UAGrade;          // exposure, contrast, saturation, how much of the light is shown as it is (0 film, 1 plain)
half4 _UAShadowTint;     // colour of the dark tones
half4 _UALightTint;      // colour of the bright tones
half4 _UAFogColor;
half4 _UAFogSun;         // the fog's colour towards the sun
float4 _UAFogP;          // density, 1 / height it thins out over, its base height, how narrow the sun's glow is
float4 _UASunDir;        // towards the sun

// ---------------------------------------------------------------- the light volume

struct UALit { half sky; half sun; half3 bounce; };

UALit UASample(float3 world, half3 n)
{
    UALit l;
    float3 at = (world + n * 0.6 - _UALightMin.xyz) * _UALightInv.xyz;
    half4 v = tex3D(_UALight, at);
    // beside a wall half the sky is gone, but the wall's own side never saw it: counted once, not twice
    half open = saturate(v.r * lerp(1.0h, 1.85h, 1.0h - abs(n.y)));
    // light goes round corners (off floors and walls, again and again): half open is more than half lit
    l.sky = lerp(1.0h, lerp(_UALightP.w, 1.0h, open * (1.55h - 0.55h * open)), _UALightP.x);
    l.sun = lerp(1.0h, dot(v, _UALightPick), _UALightP.x);
#ifdef UA_LOW
    l.bounce = _UABounce.rgb * (0.3h * _UALightP.x);
#else
    // sunlit surfaces in the neighbourhood send light back, most of all up from the ground
    half wide = dot(tex3Dlod(_UALight, float4(at, 2.0)), _UALightPick);
    l.bounce = _UABounce.rgb * ((wide * (0.85h - 0.35h * n.y) + 0.05h) * _UALightP.x);
#endif
    return l;
}

// how much of the baked sun counts at this place: nothing near the camera where the real shadows are
half UAFar(float3 world)
{
    return saturate((distance(_WorldSpaceCameraPos, world) - _UALightP.y) * _UALightP.z);
}

half UASun(half atten, half sun, float3 world)
{
    // (where no sun comes at all, in tunnels and closed rooms, there is none, whatever the real shadows leave out)
    return min(atten, lerp(1.0h, smoothstep(0.12h, 0.82h, sun), UAFar(world))) * saturate(sun * 10.0h);
}

// ---------------------------------------------------------------- lighting of the surface shaders

inline void LightingUA_GI(SurfaceOutputStandard s, UnityGIInput data, inout UnityGI gi)
{
    UALit l = UASample(data.worldPos, s.Normal);
    data.atten = UASun(data.atten, l.sun, data.worldPos);
    half texture_ao = s.Occlusion;
    s.Occlusion *= l.sky;
    LightingStandard_GI(s, data, gi);
    gi.indirect.diffuse += l.bounce * texture_ao;
}

inline half4 LightingUA(SurfaceOutputStandard s, float3 viewDir, UnityGI gi)
{
#ifdef UA_LOW
    half4 c;
    c.rgb = s.Albedo * (gi.light.color * saturate(dot(s.Normal, gi.light.dir)) + gi.indirect.diffuse) * (1 - s.Metallic * 0.6h);
    c.a = s.Alpha;
    return c;
#else
    return LightingStandard(s, viewDir, gi);
#endif
}

// ---------------------------------------------------------------- fog and film

half3 UAFog(half3 c, float3 world)
{
    float3 d = world - _WorldSpaceCameraPos;
    float len = max(length(d), 0.001);
#ifdef UNITY_PASS_FORWARDADD
    float amount = _UAFogP.x * len;
    return c * exp(-amount * amount);
#else
    float3 dir = d / len;
    // the fog between the eye and the surface, denser near the ground
    float k = d.y * _UAFogP.y;
    float along = abs(k) > 0.01 ? (1.0 - exp(-k)) / k : 1.0;
    float amount = _UAFogP.x * exp(-max(0.0, _WorldSpaceCameraPos.y - _UAFogP.z) * _UAFogP.y) * along * len;
    half t = exp(-min(amount * (0.35 + 0.65 * saturate(len * 0.012)), 20.0));
    half glow = pow(saturate(dot(dir, _UASunDir.xyz)), _UAFogP.w);
    return lerp(lerp(_UAFogColor.rgb, _UAFogSun.rgb, glow), c, t);
#endif
}

// soft shoulder for the bright tones, an almost straight foot: shade stays readable
half3 UAFilmCurve(half3 x)
{
    half3 film = saturate(x * (2.51h * x + 0.32h) / (x * (2.43h * x + 0.92h) + 0.23h));
    // the bright, clear picture of the plain light: every colour as the texture has it, only the glare rounded off
    half3 over = max(0, x - 0.72h);
    half3 plain = min(x, 0.72h) + over / (1 + over * 3.5714h);
    return lerp(film, plain, _UAGrade.w);
}

// the grade of the time of day on a picture that is through the curve already (the sky)
half3 UAGraded(half3 c)
{
    half lum = dot(c, half3(0.2126h, 0.7152h, 0.0722h));
    c = lerp(lum.xxx, c, _UAGrade.z);
    c *= lerp(_UAShadowTint.rgb, _UALightTint.rgb, saturate(lum * 1.6h));
    // contrast round the middle grey, as a power: nothing dark falls to black
    return pow(max(c, 1e-4h) * 5.5556h, _UAGrade.y) * 0.18h;
}

half3 UAFilm(half3 c)
{
    return UAGraded(UAFilmCurve(max(0, c) * _UAGrade.x));
}

// light added by a lamp or a flash: a soft end to it, so that a blast close by colours things and does not burn them out
half3 UAAdded(half3 c)
{
    c *= _UAGrade.x * (0.8h - 0.4h * _UAGrade.w);
    half most = max(c.r, max(c.g, c.b)) * 1.35h;
    return c / sqrt(1 + most * most);
}

// the last step of every opaque material: fog, then film (light added by lamps: only dimmed by the fog)
half3 UAFinish(half3 c, float3 world)
{
#ifdef UNITY_PASS_FORWARDADD
    return UAAdded(UAFog(c, world));
#else
    return UAFilm(UAFog(c, world));
#endif
}

#endif
