// A photographed sky (Tools/skies): the upper half from 3 degrees under the horizon to the zenith, turned so its
// sun stands where the map's sun is; it goes over into the fog along the horizon as the land does. The picture
// is through the film curve already.
Shader "UA/Sky"
{
    Properties
    {
        [NoScaleOffset] _Sky ("Sky (upper half)", 2D) = "grey" {}
        _Yaw ("Turn (degrees)", Float) = 0
        _Bright ("Brightness", Float) = 1
        _Haze ("Haze at the horizon", Range(0,1)) = 0.8
        _HazeUp ("The haze reaches up to (sine)", Range(0.02,0.6)) = 0.12
    }
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" }
        Cull Off ZWrite Off
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "UACore.cginc"
            sampler2D _Sky;
            float _Yaw;
            half _Bright, _Haze, _HazeUp;
            struct v2f { float4 pos : SV_POSITION; float3 dir : TEXCOORD0; };
            v2f vert (float4 vertex : POSITION)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(vertex);
                o.dir = vertex.xyz;
                return o;
            }
            fixed4 frag (v2f i) : SV_Target
            {
                float3 d = normalize(i.dir);
                float u = atan2(d.x, d.z) * 0.15915494 + 0.5 - _Yaw / 360.0;
                float v = (asin(clamp(d.y, -1.0, 1.0)) * 57.29578 + 3.0) / 93.0;
                // the seam where u wraps: the mip level taken from the direction, not from the jump in u
                half3 c = tex2Dlod(_Sky, float4(frac(u), saturate(v), 0, 0)).rgb * _Bright;
                half glow = pow(saturate(dot(normalize(float3(d.x, max(d.y, 0.0), d.z)), _UASunDir.xyz)), _UAFogP.w);
                half3 fog = UAFilmCurve(lerp(_UAFogColor.rgb, _UAFogSun.rgb, glow) * _UAGrade.x);
                half haze = 1.0h - smoothstep(-0.02h, _HazeUp, (half)d.y);
                c = lerp(c, fog, saturate(haze * _Haze + step(d.y, -0.03)));
                return fixed4(UAGraded(c), 1);
            }
            ENDCG
        }
    }
    Fallback Off
}
