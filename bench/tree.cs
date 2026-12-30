static Node Grow(int depth, ref uint state)
{
    state = state * 1664525 + 1013904223;
    var node = new Node(state / 65536);
    if (depth > 0)
    {
        uint count = node.Value % 5 + 1;
        for (uint i = 0; i < count; i++) node.Children.Add(Grow(depth - 1, ref state));
    }
    return node;
}

static ulong Sum(Node node)
{
    ulong total = node.Value;
    foreach (Node child in node.Children) total += Sum(child);
    return total;
}

uint state = 1;
ulong total = 0;
for (int i = 0; i < 200; i++) total += Sum(Grow(9, ref state));
Console.WriteLine(total);

class Node(uint value)
{
    public readonly uint Value = value;
    public readonly List<Node> Children = [];
}
