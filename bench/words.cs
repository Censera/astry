using System.Text;

const int Slots = 65536;

static int SlotOf(Words words, string name)
{
    uint hash = 2166136261;
    foreach (char letter in name) hash = (hash ^ letter) * 16777619;
    int slot = (int)(hash % Slots);
    while (true)
    {
        int at = words.Slots[slot];
        if (at == 0 || words.Names[at - 1] == name) return slot;
        slot = (slot + 1) % Slots;
    }
}

static void Add(Words words, string name)
{
    int slot = SlotOf(words, name);
    int at = words.Slots[slot];
    if (at > 0)
    {
        words.Counts[at - 1]++;
    }
    else
    {
        words.Names.Add(name);
        words.Counts.Add(1);
        words.Slots[slot] = words.Names.Count;
    }
}

var text = new List<byte>();
uint state = 1;
for (int i = 0; i < 2000000; i++)
{
    state = state * 1664525 + 1013904223;
    uint number = state / 65536 % 30000;
    do
    {
        text.Add((byte)(number % 26 + 97));
        number /= 26;
    } while (number != 0);
    text.Add((byte)' ');
}
var words = new Words(new int[Slots], [], []);
for (int round = 0; round < 5; round++)
{
    var letters = new StringBuilder();
    foreach (byte letter in text)
    {
        if (letter == ' ')
        {
            Add(words, letters.ToString());
            letters.Clear();
        }
        else
        {
            letters.Append((char)letter);
        }
    }
}
int best = 0;
for (int i = 0; i < words.Counts.Count; i++)
{
    if (words.Counts[i] > words.Counts[best]) best = i;
}
Console.WriteLine($"{words.Names.Count} {words.Names[best]} {words.Counts[best]}");

record Words(int[] Slots, List<string> Names, List<int> Counts);
