// Warm lamp light falling on a wall or the ground at night: a flat quad with a soft round falloff,
// added on top of the surface (no real light, so it costs almost nothing on phones).
Shader "UA/GlowPool"
{
    Properties
    {
        _Color ("Colour", Color) = (0.6, 0.32, 0.12, 1)
    }
    SubShader
    {
        Tags { "Queue"="Transparent+5" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Blend One One
        ZWrite Off
        Cull Off
        Offset -1, -1

        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UACore.cginc"

            fixed4 _Color;

            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 world : TEXCOORD1;
            };

            v2f vert (float4 vertex : POSITION)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(vertex);
                o.uv = vertex.xy * 2;
                o.world = mul(unity_ObjectToWorld, float4(vertex.xyz, 1)).xyz;
                return o;
            }

            fixed4 frag (v2f i) : SV_Target
            {
                float d = saturate(1 - length(i.uv));
                fixed4 c = _Color * (d * d);
                float dist = _UAFogP.x * distance(_WorldSpaceCameraPos, i.world);
                c.rgb *= exp(-dist * dist * 0.5);
                return c;
            }
            ENDCG
        }
    }
}
