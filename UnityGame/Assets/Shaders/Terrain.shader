// The land of the new maps: one large picture of the whole ground (Tools/maps: paths, tracks, fields, dust along
// the walls, damp banks, scorched places, the shade in the corners), and over it the grain of the ground close
// up: two tiling pictures (earth and grass, or earth and gravel) with their normals, chosen by the large
// picture's alpha, each only lightening and darkening the large picture (their own colour taken out).
Shader "UA/Terrain"
{
    Properties
    {
        _MainTex ("Large picture (a: second grain)", 2D) = "white" {}
        _GrainA ("Grain of the earth", 2D) = "gray" {}
        [Normal] _GrainAN ("its normals", 2D) = "bump" {}
        _GrainB ("Second grain", 2D) = "gray" {}
        [Normal] _GrainBN ("its normals", 2D) = "bump" {}
        _Tiles ("Grain sizes (m): a, b; strength; normal strength", Vector) = (3,2.4,1,1)
        _MeanA ("1 / mean of a", Vector) = (2,2,2,1)
        _MeanB ("1 / mean of b", Vector) = (2,2,2,1)
        _Smooth ("Smoothness", Range(0,1)) = 0.12
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 200

        CGPROGRAM
        #pragma surface surf UA fullforwardshadows nofog nolightmap nometa nodynlightmap nodirlightmap finalcolor:fin
        #pragma multi_compile __ UA_LOW
        #pragma target 3.0
        #include "UACore.cginc"

        sampler2D _MainTex, _GrainA, _GrainAN, _GrainB, _GrainBN;
        float4 _Tiles;
        half4 _MeanA, _MeanB;
        half _Smooth;

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
        };

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 big = tex2D(_MainTex, IN.uv_MainTex);
            float2 p = IN.worldPos.xz;
            half3 a = tex2D(_GrainA, p / _Tiles.x).rgb * _MeanA.rgb;
            half3 b = tex2D(_GrainB, p / _Tiles.y).rgb * _MeanB.rgb;
            // where they meet, the higher grains of one stand through the other
            half k = saturate((big.a - 0.5h) * 2.2h + (b.g - a.g) * 0.5h + 0.5h);
            half3 grain = lerp(a, b, k);
            // far away the grain fades into the large picture
            half near = saturate(1.35h - distance(_WorldSpaceCameraPos, IN.worldPos) * 0.012h);
            o.Albedo = big.rgb * lerp(1.0h, grain, _Tiles.z * lerp(0.45h, 1.0h, near));
        #ifndef UA_LOW
            half3 n = lerp(UnpackNormal(tex2D(_GrainAN, p / _Tiles.x)), UnpackNormal(tex2D(_GrainBN, p / _Tiles.y)), k);
            n.xy *= _Tiles.w * near;
            o.Normal = normalize(n);
        #endif
            o.Smoothness = _Smooth * k;
            o.Alpha = 1;
        }
        void fin (Input IN, SurfaceOutputStandard o, inout fixed4 color) { color.rgb = UAFinish(color.rgb, IN.worldPos); }
        ENDCG
    }
    Fallback "Diffuse"
}
