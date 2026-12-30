// The characters: the Standard lighting with the same properties (the materials keep their textures when
// switched to it), plus what keeps a far player readable against the map, as most shooters do: a light rim
// round the outline and a little light of its own, both growing with the distance (nothing close by), and
// no distance fog (a far body does not melt into the haze).
Shader "UA/Character"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Albedo", 2D) = "white" {}
        _Glossiness ("Smoothness", Range(0,1)) = 0.5
        _GlossMapScale ("Smoothness Scale", Range(0,1)) = 1
        _Metallic ("Metallic", Range(0,1)) = 0
        _MetallicGlossMap ("Metallic", 2D) = "white" {}
        _BumpScale ("Normal Scale", Float) = 1
        _BumpMap ("Normal Map", 2D) = "bump" {}
        _RimColor ("Rim Colour", Color) = (0.85, 0.9, 1, 1)
        _RimStrength ("Rim Strength", Float) = 0.75
        _Lift ("Own Light", Float) = 0.22
        _RimStart ("Rim Starts At (m)", Float) = 14
        _RimRange ("Rim Full After (m)", Float) = 30
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        LOD 200

        CGPROGRAM
        #pragma surface surf UACloth fullforwardshadows addshadow nofog nolightmap nometa nodynlightmap nodirlightmap finalcolor:fin
        #pragma multi_compile __ _NORMALMAP
        #pragma multi_compile __ _METALLICGLOSSMAP
        #pragma multi_compile __ UA_LOW
        #pragma target 3.0
        #include "../../Shaders/UACore.cginc"

        // skin and cloth: the light creeps a little round the edge of the shadow (red first, as under skin), and
        // cloth shows its nap against the light
        inline void LightingUACloth_GI(SurfaceOutputStandard s, UnityGIInput data, inout UnityGI gi) { LightingUA_GI(s, data, gi); }
        inline half4 LightingUACloth(SurfaceOutputStandard s, float3 viewDir, UnityGI gi)
        {
            half4 c = LightingUA(s, viewDir, gi);
        #ifndef UA_LOW
            half ndl = dot(s.Normal, gi.light.dir);
            half3 creep = saturate((ndl + half3(0.38h, 0.22h, 0.16h)) / half3(1.38h, 1.22h, 1.16h)) - saturate(ndl);
            half nap = 1.0h - saturate(dot(s.Normal, viewDir));
            c.rgb += s.Albedo * gi.light.color * creep * (0.75h * (1.0h - s.Metallic));
            c.rgb += s.Albedo * (gi.light.color * saturate(ndl + 0.3h) + gi.indirect.diffuse) * (nap * nap * nap * 0.35h * (1.0h - s.Smoothness));
        #endif
            return c;
        }

        sampler2D _MainTex;
        sampler2D _BumpMap;
        sampler2D _MetallicGlossMap;
        fixed4 _Color;
        half _Glossiness, _GlossMapScale, _Metallic, _BumpScale;
        fixed4 _RimColor;
        half _RimStrength, _Lift, _RimStart, _RimRange;

        struct Input
        {
            float2 uv_MainTex;
            float3 viewDir;
            float3 worldPos;
        };

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            o.Albedo = c.rgb;
        #ifdef _NORMALMAP
            float3 n = UnpackNormal(tex2D(_BumpMap, IN.uv_MainTex));
            n.xy *= _BumpScale;
            o.Normal = normalize(n);
        #endif
        #ifdef _METALLICGLOSSMAP
            fixed4 mg = tex2D(_MetallicGlossMap, IN.uv_MainTex);
            o.Metallic = mg.r;
            o.Smoothness = mg.a * _GlossMapScale;
        #else
            o.Metallic = _Metallic;
            o.Smoothness = _Glossiness;
        #endif
            float far = saturate((distance(_WorldSpaceCameraPos, IN.worldPos) - _RimStart) / max(1.0, _RimRange));
            float rim = 1.0 - saturate(dot(normalize(IN.viewDir), o.Normal));
            rim = rim * rim * rim;
            o.Emission = (_RimColor.rgb * rim * _RimStrength + c.rgb * _Lift) * far;
            o.Alpha = c.a;
        }

        // no fog on a body (a far one stays readable), only the film
        void fin (Input IN, SurfaceOutputStandard o, inout fixed4 color)
        {
        #ifdef UNITY_PASS_FORWARDADD
            color.rgb *= _UAGrade.x * 0.8h;
        #else
            color.rgb = UAFilm(color.rgb);
        #endif
        }
        ENDCG
    }
    FallBack "Diffuse"
}
