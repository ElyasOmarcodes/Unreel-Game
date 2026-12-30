// An explosion: 64 pictures of a simulated burst (Tools/fx/blast.py) on one card that stands on the ground and turns
// to the eye. Each picture melts into the next; the fire shines by itself, the smoke is as bright as the light it
// stands in (black at night), and the fog and the film curve treat it as everything else. The pictures are soft: billows
// worked out here roll through them, bright where the gas is hot, sooty in the folds.
Shader "UA/Burst"
{
    Properties
    {
        _MainTex ("64 pictures (premultiplied, fire squeezed)", 2D) = "black" {}
        _Frame ("Picture (0 .. 63)", Float) = 0
        _Light ("Light on the smoke", Vector) = (1, 1, 1, 1)
        _Tint ("Colour of the earth", Vector) = (1, 1, 1, 1)
        _Fire ("Strength of the fire", Float) = 1
        _Seed ("Where in the billows (0 .. 1)", Float) = 0
        _Flip ("Mirrored (-1) or not (1)", Float) = 1
        _Loop ("Goes round, this strong (0: once from first to last)", Float) = 0
    }
    SubShader
    {
        Tags { "Queue"="Transparent+20" "RenderType"="Transparent" "IgnoreProjector"="True" "DisableBatching"="True" }
        Blend One OneMinusSrcAlpha
        ZWrite Off
        Cull Off

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ UA_LOW
            #include "../../Shaders/UACore.cginc"

            sampler2D _MainTex;
            float _Frame, _Flip, _Seed, _Loop;
            half4 _Light, _Tint;
            half _Fire;

            struct v2f
            {
                float4 pos : SV_POSITION;
                float4 uv : TEXCOORD0;
                half2 k : TEXCOORD1;
                float3 world : TEXCOORD2;
                float3 roll : TEXCOORD3;
            };

            float2 Cell (float2 uv, float n)
            {
                n = clamp(floor(n), 0, 63);
                float row = floor(n / 8);
                return float2(n - row * 8 + uv.x, 7 - row + uv.y) / 8;
            }

            v2f vert (float4 vertex : POSITION, float2 uv : TEXCOORD0)
            {
                v2f o;
                o.world = mul(unity_ObjectToWorld, vertex).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                uv.x = (uv.x - 0.5) * _Flip + 0.5;
                o.roll = float3(uv * 17 + float2(_Seed, frac(_Seed * 7.3)) * 23, _Frame * 0.05);
                uv = uv * 0.985 + 0.0075;                       // never into the neighbour's picture
                o.uv = float4(Cell(uv, _Frame), Cell(uv, _Loop > 0 && _Frame >= 63 ? 0 : _Frame + 1));
                o.k = half2(frac(_Frame), _Loop > 0 ? _Loop : saturate((63.9 - _Frame) * 0.3));
                return o;
            }

            float Hash (float2 p)
            {
                p = frac(p * float2(0.1031, 0.1130));
                p += dot(p, p.yx + 33.33);
                return frac((p.x + p.y) * p.x * 17.17);
            }

            float Soft (float2 p)
            {
                float2 c = floor(p), f = p - c;
                f = f * f * (3 - 2 * f);
                return lerp(lerp(Hash(c), Hash(c + float2(1, 0)), f.x), lerp(Hash(c + float2(0, 1)), Hash(c + 1), f.x), f.y);
            }

            // round lumps with dark folds between them
            float Billow (float2 p)
            {
                float s = 0.571 * (1 - abs(2 * Soft(p) - 1));
                p = float2(p.x * 1.62 - p.y * 1.22, p.x * 1.22 + p.y * 1.62) + 17.1;
                s += 0.286 * (1 - abs(2 * Soft(p) - 1));
                #ifndef UA_LOW
                p = float2(p.x * 1.62 - p.y * 1.22, p.x * 1.22 + p.y * 1.62) + 9.2;
                s += 0.143 * (1 - abs(2 * Soft(p) - 1));
                #else
                s += 0.09;
                #endif
                return s;
            }

            half4 frag (v2f i) : SV_Target
            {
                float2 p = i.roll.xy - float2(0, i.roll.z);
                half d = Billow(p);
                float2 bend = (float2(d, Soft(p * 1.7 + 31.4) * 0.6 + 0.3) - 0.6) * 0.03 / 8;
                i.uv += bend.xyxy;
                half4 c = lerp(tex2D(_MainTex, i.uv.xy), tex2D(_MainTex, i.uv.zw), i.k.x) * i.k.y;
                half top = max(c.r, max(c.g, c.b));
                c.rgb /= max(0.1h, 1 - 0.9h * top);
                // fire is far redder than smoke in the sun
                half fire = saturate((c.r - 1.5h * c.b) / max(c.r, 0.002h) * 2.2h) * saturate(c.r * 1.5h / max(c.a * 0.28h, 0.02h) - 0.6h);
                fire *= saturate((d - 0.30h + 0.5h * saturate(c.r * 0.8h - 0.3h)) * 4);
                half heat = c.r * (0.35h + 1.4h * d * d);
                half3 flame = c.r * (0.25h + 1.6h * d * d) * half3(1, 0.17h + 0.48h * saturate(heat * 0.42h), 0.015h + 0.40h * saturate(heat * 0.3h - 0.42h)) * 1.1h * _Fire;
                half3 smoke = dot(c.rgb, half3(0.35h, 0.45h, 0.2h)) * (0.35h + 1.1h * d) * half3(0.90h, 0.80h, 0.70h) * _Light.rgb * _Tint.rgb;
                // the edge is torn in the folds
                half thick = saturate(c.a - (1 - d) * (1 - c.a) * 0.9h);
                c.rgb = lerp(smoke, flame, fire) * min(1, thick / max(c.a, 0.001h));
                half a = saturate(thick + dot(c.rgb, half3(0.4h, 0.4h, 0.2h)) * fire * 0.8h);
                half3 lit = UAFilm(UAFog(c.rgb / max(a, 0.004h), i.world));
                return half4(lit * a, a);
            }
            ENDCG
        }
    }
}
