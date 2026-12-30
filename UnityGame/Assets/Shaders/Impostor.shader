// Trees and grass drawn as pictures (impostors): crossed cards cut out by alpha, lit as a round crown
// (the normal leans up and out from the trunk, the same on both sides of a card), with the scene's
// shadows, light volume and wind. Cheap on phones: a tree is four cards.
Shader "UA/Impostor"
{
    Properties
    {
        _Color ("Tint", Color) = (1,1,1,1)
        _MainTex ("Atlas", 2D) = "white" {}
        _Cutoff ("Alpha cutoff", Range(0,1)) = 0.45
        _Wrap ("Light wrap", Range(0,1)) = 0.45
        _Through ("Light through the leaves", Range(0,1)) = 0.2
    }
    SubShader
    {
        Tags { "Queue"="AlphaTest" "RenderType"="TransparentCutout" "IgnoreProjector"="True" }
        LOD 200
        Cull Off

        CGPROGRAM
        #pragma surface surf UALeaf alphatest:_Cutoff addshadow vertex:vert nofog nolightmap nometa nodynlightmap nodirlightmap noforwardadd finalcolor:fin
        #pragma target 3.0
        #include "UALeaves.cginc"

        sampler2D _MainTex;
        fixed4 _Color;

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
        };

        void vert (inout appdata_full v)
        {
            // a crown is lit like a ball: up, and out from the trunk where the card is
            float3 outward = float3(v.vertex.x, 0, v.vertex.z);
            float len = length(outward);
            outward = len > 0.001 ? outward / len : float3(0, 0, 0);
            v.normal = normalize(float3(0, 1, 0) * 0.8 + outward * 0.6);
            float3 world = mul(unity_ObjectToWorld, v.vertex).xyz;
            float up = world.y - mul(unity_ObjectToWorld, float4(0, 0, 0, 1)).y;
            world += UASway(world, saturate(up * 0.12) * 0.22);
            v.vertex = mul(unity_WorldToObject, float4(world, 1));
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            o.Albedo = c.rgb;
            o.Alpha = c.a;
        }
        void fin (Input IN, SurfaceOutputStandard o, inout fixed4 color) { color.rgb = UAFinish(color.rgb, IN.worldPos); }
        ENDCG
    }
    Fallback "Legacy Shaders/Transparent/Cutout/VertexLit"
}
