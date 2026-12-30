// Window glass, visors, bottles: see-through, the sky mirrored more the flatter one looks along it.
Shader "UA/Glass"
{
    Properties
    {
        _Color ("Color (alpha: how much it hides)", Color) = (0.5,0.6,0.65,0.35)
        _MainTex ("Albedo", 2D) = "white" {}
        _Glossiness ("Smoothness", Range(0,1)) = 0.92
        _Metallic ("Metallic", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" }
        LOD 200
        CGPROGRAM
        #pragma surface surf UA alpha:premul nofog nolightmap nometa nodynlightmap nodirlightmap noforwardadd finalcolor:fin
        #pragma multi_compile __ UA_LOW
        #pragma target 3.0
        #include "UACore.cginc"
        sampler2D _MainTex;
        fixed4 _Color;
        half _Glossiness, _Metallic;
        struct Input { float2 uv_MainTex; float3 worldPos; };
        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex) * _Color;
            o.Albedo = c.rgb;
            o.Smoothness = _Glossiness;
            o.Metallic = _Metallic;
            o.Alpha = c.a;
        }
        void fin (Input IN, SurfaceOutputStandard o, inout fixed4 color) { color.rgb = UAFilm(color.rgb); }
        ENDCG
    }
    FallBack "Legacy Shaders/Transparent/Diffuse"
}
