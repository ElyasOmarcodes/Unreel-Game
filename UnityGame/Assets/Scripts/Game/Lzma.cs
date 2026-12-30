using System.IO;

namespace UA
{
    /// <summary>Reads an LZMA stream (no header: lc 3, lp 0, pb 0; its size is known): a tenth smaller than deflate for the maps' meshes. Safe beside the game: nothing shared.</summary>
    public sealed class Lzma
    {
        private const int Top = 1 << 24, Half = 1024;
        private readonly byte[] from;
        private int at;
        private readonly int end;
        private uint range = 0xFFFFFFFF, code;

        private Lzma(byte[] data, int start, int stop)
        {
            from = data;
            at = start + 1;                                     // (the first byte is always nought)
            end = stop;
            for (int i = 0; i < 4; i++) code = code << 8 | Next();
        }

        private byte Next() => at < end ? from[at++] : throw new InvalidDataException("mesh pack");

        private static ushort[] Even(int n)
        {
            var p = new ushort[n];
            for (int i = 0; i < n; i++) p[i] = Half;
            return p;
        }

        private int Bit(ushort[] p, int i)
        {
            uint chance = p[i], bound = (range >> 11) * chance;
            int bit;
            if (code < bound) { range = bound; p[i] = (ushort)(chance + (2048 - chance >> 5)); bit = 0; }
            else { range -= bound; code -= bound; p[i] = (ushort)(chance - (chance >> 5)); bit = 1; }
            if (range < Top) { range <<= 8; code = code << 8 | Next(); }
            return bit;
        }

        private int Tree(ushort[] p, int start, int bits)
        {
            int m = 1;
            for (int i = 0; i < bits; i++) m = m << 1 | Bit(p, start + m);
            return m - (1 << bits);
        }

        private int Turned(ushort[] p, int start, int bits)
        {
            int m = 1, v = 0;
            for (int i = 0; i < bits; i++) { int b = Bit(p, start + m); m = m << 1 | b; v |= b << i; }
            return v;
        }

        // lengths: [0] short or not, [1] middle or long, then the trees of 8, 8 and 256 (one place state: pb is 0)
        private int Length(ushort[] p) => Bit(p, 0) == 0 ? Tree(p, 2, 3) : Bit(p, 1) == 0 ? 8 + Tree(p, 10, 3) : 16 + Tree(p, 18, 8);

        public static byte[] Unpack(byte[] data, int start, int stop, int size)
        {
            var d = new Lzma(data, start, stop);
            var to = new byte[size];
            ushort[] letters = Even(0x300 << 3), match = Even(12), rep = Even(12), rep0 = Even(12), rep1 = Even(12), rep2 = Even(12), rep0Long = Even(12);
            ushort[] slots = Even(4 * 64), far = Even(128), align = Even(16), length = Even(18 + 256), again = Even(18 + 256);
            int state = 0, r0 = 0, r1 = 0, r2 = 0, r3 = 0, o = 0;
            while (o < size)
            {
                if (d.Bit(match, state) == 0)
                {
                    int table = 0x300 * ((o > 0 ? to[o - 1] : 0) >> 5), m = 1;
                    if (state >= 7)
                    {
                        int other = to[o - r0 - 1];
                        do
                        {
                            int want = other >> 7 & 1;
                            other <<= 1;
                            int b = d.Bit(letters, table + ((1 + want) << 8) + m);
                            m = m << 1 | b;
                            if (want != b) break;
                        } while (m < 0x100);
                    }
                    while (m < 0x100) m = m << 1 | d.Bit(letters, table + m);
                    to[o++] = (byte)m;
                    state = state < 4 ? 0 : state < 10 ? state - 3 : state - 6;
                    continue;
                }
                int n;
                if (d.Bit(rep, state) == 0)
                {
                    r3 = r2; r2 = r1; r1 = r0;
                    n = d.Length(length);
                    state = state < 7 ? 7 : 10;
                    int slot = d.Tree(slots, (n < 4 ? n : 3) * 64, 6);
                    if (slot < 4) r0 = slot;
                    else
                    {
                        int direct = (slot >> 1) - 1;
                        uint back = (2u | (uint)(slot & 1)) << direct;
                        if (slot < 14) back += (uint)d.Turned(far, (int)back - slot, direct);
                        else
                        {
                            uint v = 0;
                            for (int i = 0; i < direct - 4; i++)
                            {
                                d.range >>= 1;
                                uint low = d.code < d.range ? 0u : 1u;
                                if (low == 1) d.code -= d.range;
                                v = v << 1 | low;
                                if (d.range < Top) { d.range <<= 8; d.code = d.code << 8 | d.Next(); }
                            }
                            back += (v << 4) + (uint)d.Turned(align, 0, 4);
                        }
                        r0 = (int)back;
                    }
                }
                else
                {
                    if (d.Bit(rep0, state) == 0)
                    {
                        if (d.Bit(rep0Long, state) == 0)
                        {
                            state = state < 7 ? 9 : 11;
                            to[o] = to[o - r0 - 1];
                            o++;
                            continue;
                        }
                    }
                    else
                    {
                        int back;
                        if (d.Bit(rep1, state) == 0) back = r1;
                        else
                        {
                            if (d.Bit(rep2, state) == 0) back = r2;
                            else { back = r3; r3 = r2; }
                            r2 = r1;
                        }
                        r1 = r0;
                        r0 = back;
                    }
                    n = d.Length(again);
                    state = state < 7 ? 8 : 11;
                }
                n += 2;
                int q = o - r0 - 1;
                if (q < 0 || o + n > size) throw new InvalidDataException("mesh pack");
                for (; n > 0; n--) to[o++] = to[q++];
            }
            return to;
        }
    }
}
