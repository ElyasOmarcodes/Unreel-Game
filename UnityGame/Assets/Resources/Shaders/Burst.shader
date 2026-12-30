// An explosion: 64 pictures of a simulated burst (Tools/fx/blast.py) on one card that stands on the ground and turns
// to the eye. Each picture melts into the next; the fire shines by itself, the smoke is as bright as the light it
// stands in (black at night), and the fog and the film curve treat it as everything else.
Shader "UA/Burst"
{
    Properties
    {
        _MainTex ("64 pictures (premultiplied, fire squeezed)", 2D) = "black" {}
        _Frame ("Picture (0 .. 63)", Float) = 0
        _Light ("Light on the smoke", Vector) = (1, 1, 1, 1)
        _Tint ("Colour of the earth", Vector) = (1, 1, 1, 1)
        _Fire ("Strength of the fire", Float) = 1
        _Flip ("Mirrored (-1) or not (1)", Float) = 1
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
            #include "../../Shaders/UACore.cginc"

            sampler2D _MainTex;
            float _Frame, _Flip;
            half4 _Light, _Tint;
            half _Fire;

            struct v2f
            {
                float4 pos : SV_POSITION;
                float4 uv : TEXCOORD0;
                half2 k : TEXCOORD1;
                float3 world : TEXCOORD2;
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
                uv = uv * 0.985 + 0.0075;                       // never into the neighbour's picture
                o.uv = float4(Cell(uv, _Frame), Cell(uv, _Frame + 1));
                o.k = half2(frac(_Frame), saturate((63.9 - _Frame) * 0.3));
                return o;
            }

            half4 frag (v2f i) : SV_Target
            {
                half4 c = lerp(tex2D(_MainTex, i.uv.xy), tex2D(_MainTex, i.uv.zw), i.k.x) * i.k.y;
                half top = max(c.r, max(c.g, c.b));
                c.rgb /= max(0.1h, 1 - 0.9h * top);
                // fire is far redder than smoke in the sun
                half fire = saturate((c.r - 1.5h * c.b) / max(c.r, 0.002h) * 2.2h) * saturate(c.r * 1.5h / max(c.a * 0.28h, 0.02h) - 0.6h);
                c.rgb *= lerp(_Light.rgb * _Tint.rgb, _Fire.xxx, fire);
                half a = saturate(c.a + dot(c.rgb, half3(0.4h, 0.4h, 0.2h)) * fire * 0.8h);
                half3 lit = UAFilm(UAFog(c.rgb / max(a, 0.004h), i.world));
                return half4(lit * a, a);
            }
            ENDCG
        }
    }
}
