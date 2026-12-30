using System;
using System.Collections.Generic;
using System.IO;

namespace UA
{
    /// <summary>
    /// The maps' meshes written small and read back fast. A corner is told by how it differs from the corners of its
    /// triangle that are already known, a triangle by which of its corners are new; the differences, sorted by kind,
    /// are deflated. Places are kept to half a millimetre on one grid for the whole map (pieces that touch still
    /// touch), everything else exactly. Written when the game is built, read when a map is loaded; no Unity in here,
    /// so the reading runs beside the game.
    /// </summary>
    public static class MeshCodec
    {
        public const float Step = 1f / 2048f;

        /// <summary>One mesh: 'Stride' bytes a corner, the place (three floats) first; triangles of one kind.</summary>
        public class Raw
        {
            public int Stride, Corners;
            public byte[] Data;
            public int[] Index;
        }

        // ------------------------------------------------------------------ writing

        /// <summary>The meshes one after another, deflated; only the corners in use are kept, in the order the triangles need them. 'stronger': packs a stream as LZMA (see Lzma), or null.</summary>
        public static byte[] Write(IList<Raw> meshes, Func<byte[], byte[]> stronger = null)
        {
            var all = new MemoryStream();
            var w = new BinaryWriter(all);
            foreach (var m in meshes)
            {
                int n = m.Index.Length;
                var name = new int[m.Corners];
                for (int i = 0; i < name.Length; i++) name[i] = -1;
                var order = new List<int>();
                var code = new int[n];
                var triangles = Turned(m.Index, name, order, code);
                int used = order.Count;
                w.Write(used); w.Write(n); w.Write((byte)m.Stride);
                for (int plane = 0; plane < 3; plane++)
                    for (int i = 0; i < n; i++) w.Write((byte)(code[i] >> (8 * plane)));
                // the places on the grid
                var place = new int[used * 3];
                for (int v = 0; v < used; v++)
                    for (int a = 0; a < 3; a++) place[v * 3 + a] = (int)Math.Round(BitConverter.ToSingle(m.Data, order[v] * m.Stride + a * 4) / Step);
                var from = From(triangles, used);
                for (int a = 0; a < 3; a++)
                {
                    var d = new int[used];
                    for (int v = 0; v < used; v++)
                    {
                        int e = place[v * 3 + a] - Guess(place, from, v, a);
                        d[v] = (e << 1) ^ (e >> 31);
                    }
                    for (int plane = 0; plane < 4; plane++)
                        for (int v = 0; v < used; v++) w.Write((byte)(d[v] >> (8 * plane)));
                }
                for (int b = 12; b < m.Stride; b++)
                    for (int v = 0; v < used; v++)
                    {
                        int f = from[v * 2];
                        w.Write((byte)(m.Data[order[v] * m.Stride + b] - (f < 0 ? 0 : m.Data[order[f] * m.Stride + b])));
                    }
            }
            w.Flush();
            var strong = stronger?.Invoke(all.ToArray());
            if (strong != null)
            {
                var small = new byte[strong.Length + 4];
                BitConverter.GetBytes((uint)all.Length | 0x80000000u).CopyTo(small, 0);   // (the highest bit: LZMA)
                Buffer.BlockCopy(strong, 0, small, 4, strong.Length);
                return small;
            }
            var packed = new MemoryStream();
            using (var z = new System.IO.Compression.DeflateStream(packed, System.IO.Compression.CompressionLevel.Optimal, true)) z.Write(all.GetBuffer(), 0, (int)all.Length);
            var result = new byte[packed.Length + 4];
            BitConverter.GetBytes((int)all.Length).CopyTo(result, 0);
            Buffer.BlockCopy(packed.GetBuffer(), 0, result, 4, (int)packed.Length);
            return result;
        }

        /// <summary>The triangles with their corners named anew in the order they come up; a corner's code: 0 for a new one, else how far back.</summary>
        private static int[] Turned(int[] index, int[] name, List<int> order, int[] code)
        {
            var now = new int[index.Length];
            for (int i = 0; i < index.Length; i++)
            {
                int v = index[i];
                if (name[v] < 0) { name[v] = order.Count; order.Add(v); code[i] = 0; now[i] = name[v]; continue; }
                now[i] = name[v];
                code[i] = order.Count - name[v];
            }
            return now;
        }

        // ------------------------------------------------------------------ both ways

        /// <summary>For every corner the two known ones it is guessed from: of the triangle it first comes up in, else the one before it.</summary>
        private static int[] From(int[] index, int corners)
        {
            var from = new int[corners * 2];
            int next = 0;
            for (int t = 0; t + 2 < index.Length; t += 3)
            {
                int a = index[t], b = index[t + 1], c = index[t + 2];
                int known = next;
                if (a == next) { Two(from, next++, b < known ? b : -1, c < known ? c : -1); }
                if (b == next) { Two(from, next++, a, c < known ? c : -1); }
                if (c == next) { Two(from, next++, b, a); }
            }
            return from;
        }

        private static void Two(int[] from, int v, int one, int other)
        {
            if (one < 0) { one = other; other = -1; }
            if (one < 0) one = v - 1;
            from[v * 2] = one;
            from[v * 2 + 1] = other < 0 ? one : other;
        }

        private static int Guess(int[] place, int[] from, int v, int a)
        {
            int f = from[v * 2];
            return f < 0 ? 0 : (place[f * 3 + a] + place[from[v * 2 + 1] * 3 + a]) >> 1;
        }

        // ------------------------------------------------------------------ reading

        public static List<Raw> Read(byte[] packed, int start, int length)
        {
            int size = BitConverter.ToInt32(packed, start);
            var d = size < 0 ? Lzma.Unpack(packed, start + 4, start + length, size & int.MaxValue) : Inflate(packed, start + 4, start + length, size);
            var meshes = new List<Raw>();
            int p = 0;
            while (p < d.Length)
            {
                int used = BitConverter.ToInt32(d, p), n = BitConverter.ToInt32(d, p + 4), stride = d[p + 8];
                p += 9;
                var index = new int[n];
                int next = 0;
                for (int i = 0; i < n; i++)
                {
                    int code = d[p + i] | d[p + n + i] << 8 | d[p + 2 * n + i] << 16;
                    index[i] = code == 0 ? next++ : next - code;
                }
                p += 3 * n;
                var from = From(index, used);
                var place = new int[used * 3];
                for (int a = 0; a < 3; a++)
                {
                    for (int v = 0; v < used; v++)
                    {
                        int e = d[p + v] | d[p + used + v] << 8 | d[p + 2 * used + v] << 16 | d[p + 3 * used + v] << 24;
                        place[v * 3 + a] = Guess(place, from, v, a) + ((int)((uint)e >> 1) ^ -(e & 1));
                    }
                    p += 4 * used;
                }
                var data = new byte[used * stride];
                var one = new float[used * 3];
                for (int i = 0; i < one.Length; i++) one[i] = place[i] * Step;
                for (int v = 0; v < used; v++) Buffer.BlockCopy(one, v * 12, data, v * stride, 12);
                for (int b = 12; b < stride; b++)
                {
                    for (int v = 0; v < used; v++)
                    {
                        int f = from[v * 2];
                        data[v * stride + b] = (byte)(d[p + v] + (f < 0 ? 0 : data[f * stride + b]));
                    }
                    p += used;
                }
                meshes.Add(new Raw { Stride = stride, Corners = used, Data = data, Index = index });
            }
            return meshes;
        }

        // ------------------------------------------------------------------ inflate (RFC 1951), our own: the same on every phone

        private static readonly ushort[] LengthBase = { 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258 };
        private static readonly byte[] LengthMore = { 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0 };
        private static readonly ushort[] FarBase = { 1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577 };
        private static readonly byte[] FarMore = { 0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13 };
        private static readonly byte[] Order = { 16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15 };

        /// <summary>A table of all 15-bit beginnings: which sign (the upper bits) of how many bits (the lower four).</summary>
        private static int[] Table(byte[] lengths, int start, int count)
        {
            var table = new int[1 << 15];
            var firsts = new int[17];
            var many = new int[16];
            for (int i = 0; i < count; i++) many[lengths[start + i]]++;
            many[0] = 0;
            for (int b = 1; b < 16; b++) firsts[b + 1] = (firsts[b] + many[b]) << 1;
            for (int s = 0; s < count; s++)
            {
                int b = lengths[start + s];
                if (b == 0) continue;
                int code = firsts[b]++, turned = 0;
                for (int k = 0; k < b; k++) turned |= (code >> k & 1) << (b - 1 - k);
                for (int k = turned; k < 1 << 15; k += 1 << b) table[k] = s << 4 | b;
            }
            return table;
        }

        private static byte[] Inflate(byte[] from, int at, int end, int size)
        {
            var to = new byte[size];
            int o = 0, bits = 0;
            ulong hold = 0;
            void Fill() { while (bits <= 48) { if (at < end) hold |= (ulong)from[at] << bits; at++; bits += 8; } }
            int Take(int n) { int v = (int)(hold & ((1UL << n) - 1)); hold >>= n; bits -= n; return v; }
            bool last = false;
            while (!last)
            {
                Fill();
                last = Take(1) == 1;
                int kind = Take(2);
                if (kind == 0)
                {
                    Take(bits & 7);
                    Fill();
                    int n = Take(16);
                    Take(16);
                    for (; n > 0; n--) { Fill(); to[o++] = (byte)Take(8); }
                    continue;
                }
                if (kind == 3) throw new InvalidDataException("mesh pack");
                var lengths = new byte[320];
                int letters = 288, fars = 30;
                if (kind == 1)
                {
                    for (int i = 0; i < 288; i++) lengths[i] = (byte)(i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8);
                    for (int i = 0; i < 30; i++) lengths[288 + i] = 5;
                }
                else
                {
                    letters = Take(5) + 257;
                    fars = Take(5) + 1;
                    int few = Take(4) + 4;
                    var small = new byte[19];
                    for (int i = 0; i < few; i++) { Fill(); small[Order[i]] = (byte)Take(3); }
                    var first = Table(small, 0, 19);
                    for (int i = 0; i < letters + fars;)
                    {
                        Fill();
                        int e = first[hold & 32767];
                        Take(e & 15);
                        int s = e >> 4;
                        if (s < 16) { lengths[i++] = (byte)s; continue; }
                        byte again = s == 16 ? lengths[i - 1] : (byte)0;
                        for (int k = s == 16 ? 3 + Take(2) : s == 17 ? 3 + Take(3) : 11 + Take(7); k > 0; k--) lengths[i++] = again;
                    }
                }
                int[] letter = Table(lengths, 0, letters), far = Table(lengths, letters, fars);
                while (true)
                {
                    if (bits < 48) while (bits <= 56) { if (at < end) hold |= (ulong)from[at] << bits; at++; bits += 8; }
                    int e = letter[hold & 32767];
                    if (e == 0) throw new InvalidDataException("mesh pack");
                    hold >>= e & 15; bits -= e & 15;
                    int s = e >> 4;
                    if (s < 256) { to[o++] = (byte)s; continue; }
                    if (s == 256) break;
                    s -= 257;
                    int n = LengthBase[s] + Take(LengthMore[s]);
                    e = far[hold & 32767];
                    hold >>= e & 15; bits -= e & 15;
                    int back = FarBase[e >> 4] + Take(FarMore[e >> 4]);
                    for (int q = o - back; n > 0; n--) to[o++] = to[q++];
                }
            }
            if (o != size) throw new InvalidDataException("mesh pack");
            return to;
        }
    }
}
