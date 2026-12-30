using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace UA
{
    /// <summary>The walls that blasts break (Breakable): the host marks them, everyone gets the list of the broken ones with where the blast was.</summary>
    public partial class Session
    {
        private readonly Dictionary<byte, Vector3> broken = new Dictionary<byte, Vector3>();
        private bool breaksInit;

        private void ClearBreaks()
        {
            broken.Clear();
            breaksInit = false;
            foreach (var b in Breakable.All) b.Restore();
        }

        private void BreakNow(int index, Vector3 from, bool show)
        {
            if (index < 0 || index >= Breakable.All.Count || index > 254) return;
            Breakable.All[index].Break(show, from);
        }

        /// <summary>Host: a blast at a place breaks what stands within its reach.</summary>
        private void HostBreak(Vector3 pos, float reach)
        {
            if (!IsHost) return;
            for (int i = 0; i < Breakable.All.Count && i < 255; i++)
            {
                var b = Breakable.All[i];
                if (b.Broken || b.Distance(pos) > reach * (b.Kind == Breakable.Boards ? 1.4f : 1f)) continue;
                HostBreakOne(i, pos);
            }
        }

        /// <summary>Host, auto test: this one breaks.</summary>
        public void TestBreak(Breakable b, Vector3 from) => HostBreakOne(Breakable.All.IndexOf(b), from);

        private void HostBreakOne(int i, Vector3 from)
        {
            if (!IsHost || i < 0 || i > 254 || Breakable.All[i].Broken) return;
            broken[(byte)i] = from;
            BreakNow(i, from, true);
            rulesDirty = true;
        }

        /// <summary>Host: a shot that ended on something solid: boards there splinter, and give way after some.</summary>
        private void ShotAtBoards(Vector3 point, Vector3 dir, float damage)
        {
            for (int i = 0; i < Breakable.All.Count && i < 255; i++)
            {
                var b = Breakable.All[i];
                if (b.Broken || b.Kind != Breakable.Boards || b.Distance(point) > 0.06f) continue;
                if ((b.Health -= damage) > 0f) return;
                HostBreakOne(i, point - dir.normalized * 1.5f);
                return;
            }
        }

        private void WriteBreaks(BinaryWriter w)
        {
            w.Write((byte)broken.Count);
            foreach (var b in broken) { w.Write(b.Key); w.Write(b.Value); }
        }

        private void ReadBreaks(BinaryReader r)
        {
            int n = r.ReadByte();
            for (int i = 0; i < n; i++)
            {
                byte id = r.ReadByte();
                var from = r.ReadVector3();
                if (broken.ContainsKey(id) || Breakable.All.Count == 0) continue;
                broken[id] = from;
                BreakNow(id, from, breaksInit);
            }
            // the list one gets on joining is the past: only what breaks from now on is seen breaking
            if (Breakable.All.Count > 0) breaksInit = true;
        }
    }
}
