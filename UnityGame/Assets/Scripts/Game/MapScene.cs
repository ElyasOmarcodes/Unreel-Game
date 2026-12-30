using UnityEngine;

namespace UA
{
    /// <summary>
    /// Sits on the root of a map scene (each map is its own scene, loaded only while it is played, so a
    /// phone holds one map in memory at a time). Tells the world when the map has arrived.
    /// </summary>
    public class MapScene : MonoBehaviour
    {
        public int Layout;
        /// <summary>Lit windows, lamp glass and halos: shown at night only.</summary>
        public Renderer[] NightLights = new Renderer[0];
        /// <summary>Real lights of the lamps (per vertex, on the players only): on at night only.</summary>
        public Light[] Lamps = new Light[0];
        /// <summary>For every metre of the map: how much sky it sees and whether the sun reaches it by day, in the evening and at night (LightVolume).</summary>
        public Texture3D Light;
        public Vector3 LightMin, LightSize = Vector3.one;

        private System.Collections.IEnumerator Start()
        {
            // its meshes first, if they came packed
            if (TryGetComponent<MeshPack>(out var pack)) yield return pack.Unpack();
            if (World.I != null) World.I.OnMapLoaded(this);
        }
    }
}
