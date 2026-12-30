// The country round a map (Tools/maps/country.py): one great picture of the mountains from above, finer near the map
// than at the edge of sight, and over it, close enough to see, the grain of what grows or lies there: crowns of trees
// where its alpha is below a half, cracked rock where it is above, each only lightening and darkening the picture.
Shader "UA/Country"
{
    Properties
    {
        _MainTex ("Great picture (a: 0 crowns, 1 rock)", 2D) = "white" {}
        _Crowns ("Crowns (grey: no change)", 2D) = "gray" {}
        _Cliff ("Rock (grey: no change)", 2D) = "gray" {}
        _Tiles ("Sizes (m): crowns, rock; strength", Vector) = (62,120,0.8,0)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 200

        CGPROGRAM
        #pragma surface surf UA nofog nolightmap nometa nodynlightmap nodirlightmap finalcolor:fin
        #pragma multi_compile __ UA_LOW
        #pragma target 3.0
        #include "UACore.cginc"

        sampler2D _MainTex, _Crowns, _Cliff;
        float4 _Tiles;

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
        };

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 big = tex2D(_MainTex, IN.uv_MainTex);
            float2 p = IN.worldPos.xz;
            half k = big.a * 2.0h - 1.0h;
        #ifdef UA_LOW
            half grain = k > 0.0h ? tex2D(_Cliff, p / _Tiles.y).g : tex2D(_Crowns, p / _Tiles.x).g;
            grain = (grain - 0.5h) * abs(k);
        #else
            // (a second look at the rock, turned and larger, hides that it repeats)
            half rock = (tex2D(_Cliff, p / _Tiles.y).g + tex2D(_Cliff, float2(p.y, -p.x) / (_Tiles.y * 2.7)).g) * 0.7h - 0.7h;
            half grain = (tex2D(_Crowns, p / _Tiles.x).g - 0.5h) * saturate(-k) + rock * saturate(k);
        #endif
            o.Albedo = big.rgb * (1.0h + 2.0h * _Tiles.z * grain);
            o.Smoothness = 0.03h;
            o.Alpha = 1;
        }
        void fin (Input IN, SurfaceOutputStandard o, inout fixed4 color) { color.rgb = UAFinish(color.rgb, IN.worldPos); }
        ENDCG
    }
    Fallback "Diffuse"
}
