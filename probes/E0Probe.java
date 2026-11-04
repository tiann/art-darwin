import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicReference;

public final class E0Probe {
  static { System.loadLibrary("e0probe"); }
  @Retention(RetentionPolicy.RUNTIME) public @interface Label { String value(); }
  @Label("retained") public static final class Node {
    public Object edge;
    public int value;
    public Node(int value) { this.value = value; }
    public int plus(int x) { return value + x; }
  }
  private static native long configuration(boolean high);
  private static native long address(Object object);
  private static native Object identity(Object object);
  private static native Object mixed(Object object, int i, long j, float f, double d, Object tail);
  private static native void referencesAndCallbacks(Node node);
  private static native void attachedThread(Node node);
  private static native void throwFromNative(Object object);
  private static native void weakCollection();
  private static volatile Throwable failure;
  private static volatile int progress;
  private static final Object monitor = new Object();
  public static void require(boolean ok, String message) {
    if (!ok) throw new AssertionError(message);
  }
  public static Object callback(Object value, int increment) {
    require(value instanceof Node, "callback object type");
    ((Node) value).value += increment;
    return identity(value);
  }
  // Android System.gc() may defer collection until a finalization request.
  public static void forceGc() { Runtime.getRuntime().gc(); }
  private static void monitorAndThreads() throws Exception {
    Thread worker = new Thread(new Runnable() {
      public void run() {
        try {
          synchronized (monitor) {
            progress = 1;
            monitor.notifyAll();
            while (progress == 1) monitor.wait();
            require(progress == 2, "monitor ordering");
            progress = 3;
            monitor.notifyAll();
          }
        } catch (Throwable problem) { failure = problem; }
      }
    }, "E0-managed-worker");
    worker.start();
    synchronized (monitor) {
      long deadline = System.nanoTime() + 10_000_000_000L;
      while (progress == 0 && System.nanoTime() < deadline) monitor.wait(100);
      require(progress == 1, "managed thread entered monitor");
      progress = 2;
      monitor.notifyAll();
    }
    worker.join(10_000);
    require(!worker.isAlive() && progress == 3 && failure == null, "monitor/thread completion");
  }
  public static void main(String[] args) throws Exception {
    boolean high = args.length == 1 && args[0].equals("high");
    long base = configuration(high);
    Node node = new Node(17);
    node.edge = node;
    Object[] objects = {node, null, "unicode-\u03bb-\ud83d\ude80"};
    int[][] matrix = new int[8][32];
    matrix[7][31] = 101;
    byte[] large = new byte[512 * 1024];
    large[0] = 12; large[large.length - 1] = 93;
    require(objects[0] == node && matrix[7][31] == 101, "object/array/vregs");
    require(identity(node) == node && identity(null) == null, "JNI object/null results");
    require(mixed(node, -19, 0x123456789abcdefL, 1.25f, -9.5, node) == node,
            "generic JNI mixed arguments");
    Field field = Node.class.getField("edge");
    field.set(node, objects);
    require(field.get(node) == objects, "reflective object field");
    Method plus = Node.class.getMethod("plus", int.class);
    require(((Integer) plus.invoke(node, 3)).intValue() == 20, "reflective invocation");
    require(Node.class.getAnnotation(Label.class).value().equals("retained"), "annotation roots");
    AtomicReference<Object> ref = new AtomicReference<Object>(node);
    require(ref.compareAndSet(node, objects) && !ref.compareAndSet(node, null), "reference CAS");
    AtomicLong atomicLong = new AtomicLong(0x123456789abcdefL);
    require(atomicLong.compareAndSet(0x123456789abcdefL, -7L), "wide CAS");
    try { throwFromNative(node); throw new AssertionError("missing native exception"); }
    catch (IllegalStateException expected) { require(expected.getMessage().equals("E0 native exception"), "exception text"); }
    try { Object nil = null; nil.toString(); throw new AssertionError("missing null exception"); }
    catch (NullPointerException expected) { }
    monitorAndThreads();
    referencesAndCallbacks(node);
    require(node.value == 22, "JNI callback mutation and local reference");
    attachedThread(node);
    require(node.value == 29, "attached native thread callback");
    weakCollection();
    for (int i = 0; i < 4; ++i) {
      Object[] pressure = new Object[2500];
      for (int j = 0; j < pressure.length; ++j) pressure[j] = new byte[1024];
      forceGc();
      require(node.edge == objects && ref.get() == objects && objects[0] == node,
              "fields/arrays/CAS roots after moving GC");
    }
    require(large[0] == 12 && large[large.length - 1] == 93, "large object retention");
    long objectAddress = address(node);
    require(high ? objectAddress > 0xffffffffL : objectAddress <= 0xffffffffL,
            "actual heap address matches control mode");
    System.out.println("E0_PROBE_PASS mode=" + (high ? "high" : "stock") +
        " base=0x" + Long.toHexString(base) + " object=0x" + Long.toHexString(objectAddress));
  }
}
