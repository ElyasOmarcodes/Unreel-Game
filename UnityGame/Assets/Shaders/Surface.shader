// Every ordinary surface of the maps, the guns and the props: Unity's Standard material (the same names, so a
// material can be moved from one to the other), lit through the map's light volume and finished as film (UACore).
// Cut out (leaves, grids) with _ALPHATEST_ON.
Shader "UA/Surface"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Albedo", 2D) = "white" {}
        _Cutoff ("Alpha Cutoff", Range(0,1)) = 0.5
        _Glossiness ("Smoothness", Range(0,1)) = 0.5
        _GlossMapScale ("Smoothness Scale", Range(0,1)) = 1
        _Metallic ("Metallic", Range(0,1)) = 0
        _MetallicGlossMap ("Metallic", 2D) = "white" {}
        _BumpScale ("Normal Scale", Float) = 1
        [Normal] _BumpMap ("Normal Map", 2D) = "bump" {}
        [HDR] _EmissionColor ("Emission", Color) = (0,0,0,1)
        _EmissionMap ("Emission Map", 2D) = "white" {}
        _DetailAlbedoMap ("Large patches x2", 2D) = "gray" {}
        [Enum(Off,0,Back,2)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "PerformanceChecks"="False" }
        LOD 200
        Cull [_Cull]

        CGPROGRAM
        #pragma surface surf UA fullforwardshadows addshadow nofog nolightmap nometa nodynlightmap nodirlightmap finalcolor:fin
        #pragma shader_feature_local _NORMALMAP
        #pragma shader_feature_local _METALLICGLOSSMAP
        #pragma shader_feature_local _EMISSION
        #pragma shader_feature_local _DETAIL_MULX2
        #pragma shader_feature_local _ALPHATEST_ON
        #pragma multi_compile __ UA_LOW
        #pragma target 3.0
        #include "UACore.cginc"

        sampler2D _MainTex, _BumpMap, _MetallicGlossMap, _EmissionMap, _DetailAlbedoMap;
        float4 _DetailAlbedoMap_ST;
        half _Glossiness, _GlossMapScale, _Metallic, _BumpScale, _Cutoff;
        half4 _EmissionColor;
        UNITY_INSTANCING_BUFFER_START(Props)
            UNITY_DEFINE_INSTANCED_PROP(fixed4, _Color)
        UNITY_INSTANCING_BUFFER_END(Props)

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
        };

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * UNITY_ACCESS_INSTANCED_PROP(Props, _Color);
        #ifdef _ALPHATEST_ON
            clip(c.a - _Cutoff);
        #endif
        #ifdef _DETAIL_MULX2
            // (the large patches lie on the same coordinates, scaled)
            c.rgb *= tex2D(_DetailAlbedoMap, IN.uv_MainTex * _DetailAlbedoMap_ST.xy).rgb * unity_ColorSpaceDouble.rgb;
        #endif
            o.Albedo = c.rgb;
        #if defined(_NORMALMAP) && !defined(UA_LOW)
            half3 n = UnpackNormal(tex2D(_BumpMap, IN.uv_MainTex));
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
        #ifdef _EMISSION
            o.Emission = tex2D(_EmissionMap, IN.uv_MainTex).rgb * _EmissionColor.rgb;
        #endif
            o.Alpha = c.a;
        }

        void fin (Input IN, SurfaceOutputStandard o, inout fixed4 color)
        {
            color.rgb = UAFinish(color.rgb, IN.worldPos);
        }
        ENDCG
    }
    FallBack "Diffuse"
}
