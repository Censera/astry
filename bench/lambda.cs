static void Change(uint[] items, Func<uint, uint> step)
{
    for (int i = 0; i < items.Length; i++) items[i] = step(items[i]);
}

static Func<uint, uint> Adder(uint amount) => x => x + amount;

static Func<uint, uint> Mixer(uint amount) => x => x ^ amount;

Func<uint, uint>[] steps = [Adder(7), Mixer(1234567), Adder(99), Mixer(7654321)];
var items = new uint[1000];
for (int i = 0; i < items.Length; i++) items[i] = (uint)i;
ulong calls = 0;
for (int round = 0; round < 200000; round++)
{
    Change(items, steps[round % 4]);
    if (round % 2 == 0)
    {
        Change(items, x =>
        {
            calls++;
            return x >> 1;
        });
    }
}
Console.WriteLine($"{calls} {items[7]}");
