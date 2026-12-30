// Walls that tell what happened to them: a sound face (mud plaster, lime, concrete) and what is under it (mud
// bricks, broken earth, bare brick), the second coming through where the plaster has gone, along the grain of
// the plaster's own relief. The mesh's vertex colour, painted when the map is made (Tools/maps):
//   r  how much of the face is gone     g  soot and damp (dark)     b  shade in corners and under edges
//   a  dust and bleaching (light)
Shader "UA/Layers"
{
    Properties
    {
        _Color ("Tint", Color) = (1,1,1,1)
        _MainTex ("Face (a: height)", 2D) = "white" {}
        [Normal] _BumpMap ("Face normals", 2D) = "bump" {}
        _Under ("Under it", 2D) = "white" {}
        [Normal] _UnderN ("its normals", 2D) = "bump" {}
        _UnderTile ("Under: repeats against the face", Float) = 1
        _Soot ("Soot and damp", Color) = (0.32,0.27,0.23,1)
        _Dust ("Dust", Color) = (0.80,0.70,0.56,1)
        _Patches ("Large patches x2", 2D) = "gray" {}
        _PatchTile ("Patches: repeats against the face", Float) = 0.13
        _Smooth ("Smoothness", Range(0,1)) = 0.08
        // _CLEAN: a face that nothing has happened to (the palaces of Al-Zahra): no second layer, no soot, no dust
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 200

        CGPROGRAM
        #pragma surface surf UA fullforwardshadows addshadow nofog nolightmap nometa nodynlightmap nodirlightmap finalcolor:fin
        #pragma shader_feature_local _CLEAN
        #pragma multi_compile __ UA_LOW
        #pragma target 3.0
        #include "UACore.cginc"

        sampler2D _MainTex, _BumpMap, _Under, _UnderN, _Patches;
        fixed4 _Color, _Soot, _Dust;
        float _UnderTile, _PatchTile;
        half _Smooth;

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
            float4 color : COLOR;
        };

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
        #ifdef _CLEAN
            fixed3 k = tex2D(_MainTex, IN.uv_MainTex).rgb * _Color.rgb;
        #ifndef UA_LOW
            k *= lerp(1.0h, tex2D(_Patches, IN.uv_MainTex * _PatchTile).rgb * unity_ColorSpaceDouble.rgb, 0.22h);
            o.Normal = UnpackNormal(tex2D(_BumpMap, IN.uv_MainTex));
        #endif
            o.Albedo = k * (1.0h - 0.6h * IN.color.g);
            o.Occlusion = IN.color.b;
            o.Smoothness = _Smooth;
            o.Alpha = 1;
        #else
            fixed4 face = tex2D(_MainTex, IN.uv_MainTex);
            fixed3 under = tex2D(_Under, IN.uv_MainTex * _UnderTile).rgb;
            // the plaster comes off from its cracks and hollows outwards, with a sharp broken edge
            half gone = saturate((IN.color.r * 1.35h - face.a * 0.75h - 0.12h) * 6.0h);
            // a thin shadow under the plaster's edge
            half lip = saturate(1.0h - abs(gone - 0.35h) * 3.0h) * step(0.02h, IN.color.r);
            fixed3 c = lerp(face.rgb * _Color.rgb, under, gone) * (1.0h - 0.45h * lip);
        #ifndef UA_LOW
            c *= lerp(1.0h, tex2D(_Patches, IN.uv_MainTex * _PatchTile).rgb * unity_ColorSpaceDouble.rgb, 0.7h);
        #endif
            c = lerp(c, c * _Soot.rgb, IN.color.g);
            c = lerp(c, _Dust.rgb * (0.65h + 0.5h * dot(c, half3(0.3, 0.59, 0.11))), IN.color.a * 0.6h);
            o.Albedo = c;
            o.Occlusion = IN.color.b;
        #ifndef UA_LOW
            half3 n = lerp(UnpackNormal(tex2D(_BumpMap, IN.uv_MainTex)), UnpackNormal(tex2D(_UnderN, IN.uv_MainTex * _UnderTile)), gone);
            o.Normal = normalize(n);
        #endif
            o.Smoothness = _Smooth;
            o.Alpha = 1;
        #endif
        }
        void fin (Input IN, SurfaceOutputStandard o, inout fixed4 color) { color.rgb = UAFinish(color.rgb, IN.worldPos); }
        ENDCG
    }
    Fallback "Diffuse"
}
