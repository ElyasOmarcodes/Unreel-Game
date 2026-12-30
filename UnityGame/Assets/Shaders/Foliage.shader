// Two-sided alpha-tested foliage: leaf clusters, hedges, grass. Vertex colour (where the mesh has one): r shade
// inside the crown, a how far the wind moves the point.
Shader "UA/Foliage"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Albedo", 2D) = "white" {}
        _Cutoff ("Alpha cutoff", Range(0,1)) = 0.5
        _Wrap ("Light wrap", Range(0,1)) = 0.5
        _Through ("Light through the leaves", Range(0,1)) = 0.35
        _Thins ("Grass: thins out in the distance", Range(0,1)) = 0
        [Toggle(_TREE)] _Tree ("Made by Tools/maps (vertex colours, normals of the crown)", Float) = 0
    }
    SubShader
    {
        Tags { "Queue"="AlphaTest" "RenderType"="TransparentCutout" "IgnoreProjector"="True" }
        LOD 200
        Cull Off

        CGPROGRAM
        #pragma surface surf UALeaf alphatest:_Cutoff addshadow vertex:vert nofog nolightmap nometa nodynlightmap nodirlightmap noforwardadd finalcolor:fin
        #pragma shader_feature_local _TREE
        #pragma target 3.0
        #include "UALeaves.cginc"

        sampler2D _MainTex;
        fixed4 _Color;
        half _Thins;
        float _UAGrassEnd;      // where the grass has gone (Settings.Apply)

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
            float4 color : COLOR;
            fixed facing : VFACE;
        };

        void vert (inout appdata_full v)
        {
        #ifdef _TREE
            float3 world = mul(unity_ObjectToWorld, v.vertex).xyz;
            world += UASway(world, v.color.a);
            v.vertex = mul(unity_WorldToObject, float4(world, 1));
        #endif
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            o.Albedo = c.rgb;
            o.Alpha = c.a;
        #ifdef _TREE
            o.Occlusion = IN.color.r;
            o.Alpha *= 1 - _Thins * saturate((distance(_WorldSpaceCameraPos, IN.worldPos) - _UAGrassEnd) * 0.1 + 1);
          #ifndef UNITY_PASS_SHADOWCASTER
            // a spray of leaves seen from its edge is a hard streak: it goes before it gets there
            float3 across = normalize(cross(ddx(IN.worldPos), ddy(IN.worldPos)));
            half facing = abs(dot(across, normalize(_WorldSpaceCameraPos - IN.worldPos)));
            o.Alpha *= saturate(facing * 3.2h - 0.10h);
          #endif
        #else
            // light the back side of a leaf card like its front
            o.Normal = IN.facing > 0 ? fixed3(0,0,1) : fixed3(0,0,-1);
        #endif
        }
        void fin (Input IN, SurfaceOutputStandard o, inout fixed4 color) { color.rgb = UAFinish(color.rgb, IN.worldPos); }
        ENDCG
    }
    Fallback "Legacy Shaders/Transparent/Cutout/VertexLit"
}
