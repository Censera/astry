static void Sort(int[] items, int start, int end)
{
    if (end - start < 2) return;
    int pivot = items[start + (end - start) / 2];
    int low = start;
    int high = end - 1;
    while (true)
    {
        while (items[low] < pivot) low++;
        while (items[high] > pivot) high--;
        if (low >= high) break;
        (items[low], items[high]) = (items[high], items[low]);
        low++;
        high--;
    }
    Sort(items, start, low);
    Sort(items, low, end);
}

var items = new int[4000000];
uint state = 1;
for (int i = 0; i < items.Length; i++)
{
    state = state * 1664525 + 1013904223;
    items[i] = (int)(state / 256);
}
Sort(items, 0, items.Length);
Console.WriteLine($"{items[0]} {items[2000000]}");
