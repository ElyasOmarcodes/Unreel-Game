// Water for phones: opaque (no sorting, no refraction), small moving waves made from a few sine waves in
// world space (no texture), the map's own sky mirrored at grazing angles, a bright glint of the sun, fog.
Shader "UA/Water"
{
    Properties
    {
        _Deep ("Deep colour", Color) = (0.03, 0.15, 0.2, 1)
        _Shallow ("Shallow colour", Color) = (0.1, 0.33, 0.38, 1)
        _Scale ("Wave size (bigger = smaller waves)", Float) = 1
        _Speed ("Wave speed", Float) = 1
        _Strength ("Wave height", Float) = 0.3
        _Flow ("Flow (x, z direction, speed)", Vector) = (0, 0, 0, 0)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }

        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fwdbase nolightmap nodirlightmap nodynlightmap novertexlight
            #pragma target 3.0
            #include "UACore.cginc"
            #include "AutoLight.cginc"

            fixed4 _Deep, _Shallow;
            float _Scale, _Speed, _Strength;
            float4 _Flow;

            struct v2f
            {
                float4 pos : SV_POSITION;
                float3 world : TEXCOORD0;
                UNITY_SHADOW_COORDS(1)
            };

            struct vin { float4 vertex : POSITION; };

            v2f vert (vin v)
            {
                v2f o;
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                UNITY_TRANSFER_SHADOW(o, float2(0, 0));
                return o;
            }

            // slope of one wave: direction, frequency (1/m), amplitude
            float2 Wave(float2 p, float2 dir, float freq, float amp, float t)
            {
                float phase = dot(dir, p) * freq + t * sqrt(freq * 9.8);
                return dir * (freq * amp * cos(phase));
            }

            fixed4 frag (v2f i) : SV_Target
            {
                // running water (channels, cascades): the whole wave pattern drifts downstream
                float2 p = (i.world.xz - _Flow.xy * _Flow.z * _Time.y) * _Scale;
                float t = _Time.y * _Speed;
                // the waves run into each other: bent by slower ones, they never line up as stripes
                float2 q = p + 0.55 * float2(sin(p.y * 0.83 + t * 0.55) + 0.6 * sin(p.x * 0.41 + p.y * 1.7 - t * 0.4),
                                             sin(p.x * 0.71 - t * 0.47) + 0.6 * sin(p.y * 0.37 - p.x * 1.9 + t * 0.5));
                float2 r2 = q + 0.16 * float2(sin(q.y * 3.7 + t), sin(q.x * 4.3 - t * 1.2));
                // far away the small ones are too fine to see one by one
                float far = distance(_WorldSpaceCameraPos, i.world) * _Scale;
                float2 g = Wave(q, float2(0.8, 0.6), 0.9, 0.040, t)
                         + Wave(q, float2(-0.45, 0.89), 1.7, 0.026, t)
                         + Wave(r2, float2(0.97, -0.24), 3.1, 0.015, t) / (1 + far * 0.03)
                         + Wave(r2, float2(-0.7, -0.71), 5.3, 0.009, t) / (1 + far * 0.06)
                         + Wave(r2, float2(0.2, 0.98), 8.9, 0.005, t) / (1 + far * 0.12);
                g /= 1 + far * 0.012;
                float3 n = normalize(float3(-g.x * _Strength * 10, 1, -g.y * _Strength * 10));
                float3 view = normalize(_WorldSpaceCameraPos - i.world);
                float3 light = normalize(_WorldSpaceLightPos0.xyz);
                // looking down: the colour of the water; looking along it: the sky
                float facing = saturate(dot(n, view));
                float fresnel = 0.04 + 0.96 * pow(1 - facing, 5);
                fixed3 body = lerp(_Deep.rgb, _Shallow.rgb, saturate(view.y * 1.2));
                UALit lit = UASample(i.world, half3(0, 1, 0));
                UNITY_LIGHT_ATTENUATION(atten, i, i.world);
                half sun = UASun(atten, lit.sun, i.world);
                half3 skyLight = ShadeSH9(half4(0, 1, 0, 1)) * lit.sky;
                body *= skyLight * 1.1 + _LightColor0.rgb * (saturate(dot(n, light)) * 0.35 * sun);
                fixed3 sky = lerp(skyLight, _UAFogColor.rgb, 0.5) * 1.1;
                // the sky of this map, mirrored (the same picture the surfaces reflect)
                float3 r = reflect(-view, n);
                r.y = abs(r.y) + 0.02;
                half4 mirror = UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0, r, 0.5);
                sky = lerp(sky, DecodeHDR(mirror, unity_SpecCube0_HDR) * lerp(0.35, 1.0, lit.sky), 0.85);
                float glint = pow(saturate(dot(reflect(-light, n), view)), 180) * 2.5;
                half3 c = lerp(body, sky, saturate(fresnel)) + _LightColor0.rgb * (glint * sun);
                return fixed4(UAFinish(c, i.world), 1);
            }
            ENDCG
        }
    }
    Fallback "Diffuse"
}
