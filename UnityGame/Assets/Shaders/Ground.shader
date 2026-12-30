// Ground of the hill village: four tiling textures (grass, dirt, gravel, rock) blended by the mesh's vertex
// colour (r dirt, g grass, b gravel, a rock), projected from above in world space; where two meet, the lighter
// (higher) grains of one come through the other. Paved paths on top where the path mask says so: the stones come
// in one by one at its soft edge (the lighter stones first, the joints last), over the trodden dirt beside them.
Shader "UA/Ground"
{
    Properties
    {
        _Grass ("Grass", 2D) = "white" {}
        _Dirt ("Dirt", 2D) = "white" {}
        _Gravel ("Gravel", 2D) = "white" {}
        _Rock ("Rock", 2D) = "white" {}
        _GrassTint ("Grass tint", Color) = (1,1,1,1)
        _Tiles ("Tile size: grass, dirt, gravel, rock (m)", Vector) = (5,4,3,8)
        _Path ("Path stones", 2D) = "gray" {}
        _PathMask ("Path mask (r)", 2D) = "black" {}
        _PathArea ("Path mask area: x0, z0, size; stone tile (m)", Vector) = (0,0,1,2.5)
        _PathTint ("Path stone tint", Color) = (1,1,1,1)
        [NoScaleOffset] _Country ("Great picture of the country", 2D) = "white" {}
        _CountryEdge ("It begins and it is all, from the middle (m)", Vector) = (138,167,0,0)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 200

        CGPROGRAM
        #pragma surface surf UA fullforwardshadows nofog nolightmap nometa nodynlightmap nodirlightmap finalcolor:fin
        #pragma multi_compile __ UA_LOW
        #pragma shader_feature_local _COUNTRY
        #pragma target 3.0
        #include "UACore.cginc"

        sampler2D _Grass, _Dirt, _Gravel, _Rock, _Path, _PathMask;
        fixed4 _GrassTint, _PathTint;
        float4 _Tiles, _PathArea;
    #ifdef _COUNTRY
        sampler2D _Country;
        float4 _CountryEdge;
    #endif

        struct Input
        {
            float3 worldPos;
            float4 color : COLOR;
        };

        half Lum(fixed3 c) { return dot(c, fixed3(0.3, 0.59, 0.11)); }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            float2 p = IN.worldPos.xz;
            // the second look at the grass, much larger, hides that it repeats
            fixed3 grass = tex2D(_Grass, p / _Tiles.x).rgb;
        #ifndef UA_LOW
            grass = lerp(grass, tex2D(_Grass, p.yx / (_Tiles.x * 5.3)).rgb, 0.45);
        #endif
            grass *= _GrassTint.rgb;
            fixed3 dirt = tex2D(_Dirt, p / _Tiles.y).rgb;
            fixed3 gravel = tex2D(_Gravel, p / _Tiles.z).rgb;
            // rock on steep banks: projected from the side as well, to avoid stretching
            fixed3 rock = tex2D(_Rock, (p + IN.worldPos.y) / _Tiles.w).rgb;
            half4 w = IN.color / max(0.001, dot(IN.color, 1));
            half4 h = half4(Lum(dirt), Lum(grass), Lum(gravel), Lum(rock));
            w = w * (0.35 + h);
            w = w * w;
            w /= max(0.0001, dot(w, 1));
            fixed3 ground = dirt * w.r + grass * w.g + gravel * w.b + rock * w.a;
            float mask = tex2D(_PathMask, (p - _PathArea.xy) / _PathArea.z).r;
            fixed3 stone = tex2D(_Path, p / _PathArea.w).rgb * _PathTint.rgb;
            float paved = saturate((mask - 0.5) * 3.0 + (Lum(stone) - 0.45) * 2.0 + 0.5);
        #ifdef _COUNTRY
            // where it ends the country goes on (its picture is finer in the middle: Tools/maps/country.py, uv)
            float away = max(length(p), 1.0);
            fixed3 beyond = tex2D(_Country, 0.5 + 0.5 * p * pow(away / 1150.0, 0.62) / away).rgb;
            float edge = max(abs(p.x), abs(p.y)) + 5.0 * (Lum(gravel) - 0.4);
            ground = lerp(ground, beyond, saturate((edge - _CountryEdge.x) / (_CountryEdge.y - _CountryEdge.x)));
        #endif
            o.Albedo = lerp(ground, stone, paved * step(0.01, mask));
            o.Smoothness = 0.05;
            o.Alpha = 1;
        }
        void fin (Input IN, SurfaceOutputStandard o, inout fixed4 color) { color.rgb = UAFinish(color.rgb, IN.worldPos); }
        ENDCG
    }
    Fallback "Diffuse"
}
