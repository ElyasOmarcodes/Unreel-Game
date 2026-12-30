// The burning wall of LAST STAND: a cylinder round the ring, tongues of fire climbing it out of a band of embers at
// the ground, thinner with height; it takes the fog and the film curve like everything else.
Shader "UA/Ring"
{
    Properties
    {
        _MainTex ("Noise", 2D) = "gray" {}
        _Color ("Fire", Color) = (1, 0.42, 0.10, 1)
        _Radius ("Radius (m)", Float) = 50
        _Height ("Height (m)", Float) = 34
        _Foot ("Height of the ground", Float) = 0
    }
    SubShader
    {
        Tags { "Queue"="Transparent+30" "RenderType"="Transparent" "IgnoreProjector"="True" "DisableBatching"="True" }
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
            half4 _Color;
            float _Radius, _Height, _Foot;

            struct v2f
            {
                float4 pos : SV_POSITION;
                float3 uv : TEXCOORD0;      // metres round, metres up, how high of all
                float3 world : TEXCOORD1;
            };

            v2f vert (float4 vertex : POSITION, float2 uv : TEXCOORD0)
            {
                v2f o;
                o.world = mul(unity_ObjectToWorld, vertex).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                // whole repeats of the noise round the ring (8 m each), so its ends meet
                float round8 = max(1, floor(_Radius * 6.2832 / 8 + 0.5));
                o.uv = float3(uv.x * round8, (o.world.y - _Foot) / 8, saturate((o.world.y - _Foot) / _Height));
                return o;
            }

            half4 frag (v2f i) : SV_Target
            {
                float t = _Time.y;
                half a = tex2D(_MainTex, float2(i.uv.x, i.uv.y * 0.35 - t * 0.16)).r;
                half b = tex2D(_MainTex, float2(i.uv.x * 2 + 0.37, i.uv.y * 0.9 - t * 0.38)).r;
                half high = 1 - i.uv.z;
                // tongues: where the two noises are strong, and less and less of them further up
                half fire = saturate((a * 0.62h + b * 0.55h - 0.42h - i.uv.z * 0.55h) * 3.2h);
                half ember = saturate(1 - abs(i.uv.y) * 5.5h) * (0.55h + 0.45h * b);
                half near = saturate((distance(_WorldSpaceCameraPos, i.world) - 0.6h) * 0.5h);
                half veil = 0.20h * high * high;
                half3 c = _Color.rgb * (veil + fire * (0.7h + 1.1h * fire) + ember * 1.6h);
                c.g += fire * fire * 0.35h;
                half alpha = saturate(veil * 1.1h + fire * 0.55h + ember * 0.6h) * near * saturate(high * 4);
                half3 lit = UAFilm(UAFog(c / max(_UAGrade.x, 0.3h) * 1.6h, i.world));
                return half4(lit * alpha, alpha * 0.8h);
            }
            ENDCG
        }
    }
}
