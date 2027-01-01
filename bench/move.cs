static void Step(Body[] bodies, float time)
{
    for (int i = 0; i < bodies.Length; i++)
    {
        ref Body body = ref bodies[i];
        body.X += body.Vx * time;
        body.Y += body.Vy * time;
        body.Z += body.Vz * time;
        if (body.X > 100.0f) body.Vx = -body.Vx;
    }
}

var bodies = new Body[20000];
for (int i = 0; i < bodies.Length; i++)
{
    float at = i % 100;
    bodies[i] = new Body { X = at, Y = at, Z = at, Vx = 1.0f, Vy = 2.0f, Vz = 3.0f };
}
for (int round = 0; round < 12000; round++) Step(bodies, 0.01f);
Console.WriteLine(bodies[7].Y);

struct Body
{
    public float X, Y, Z, Vx, Vy, Vz;
}
