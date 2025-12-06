# Code Transformation Diff

```diff
--- Original
+++ Transformed
@@ -16,11 +16,11 @@
 # ----------------------------------------------------
 def compute_value(x):
     # watermark spot 1
-    return x
+    return (x)
 
 def compute_value2(x,a):
     # watermark spot 1
-    return x+a
+    return (x+a)
 
 def compute_value3(x):
     # watermark spot 1
@@ -38,7 +38,7 @@
     # watermark spot 2
     z=y+5
     z= y+5
-    return z
+    return (z)
 
 
 # ----------------------------------------------------
@@ -48,7 +48,7 @@
     # watermark spot 3
     result = compute_value2(a,b)
     result = compute_value2( a , b )
-    return result
+    return (result)
 
 # ----------------------------------------------------
 # 4. boolean rovnaký význam (True vs not False)
@@ -59,7 +59,7 @@
     flag = False
     flag = not True
     flag = not False
-    return flag
+    return (flag)
 
 # ----------------------------------------------------
 # 5. ekvivalentné podmienky
@@ -67,10 +67,10 @@
 def classify_value(x):
     # watermark spot 5
     if x > 0:
-        return "positive"
+        return ("positive")
     if not (x <= 0):
-        return "positive"
-    return "non-positive"
+        return ("positive")
+    return ("non-positive")
 
 
 # ----------------------------------------------------
@@ -80,7 +80,7 @@
     # watermark spot 6
     val = a if cond else b
     val = b if not cond else a
-    return val
+    return (val)
 
 
 # ----------------------------------------------------
@@ -90,7 +90,7 @@
     # watermark spot 7
     n = len(items)
     n = sum(1 for _ in items)
-    return n
+    return (n)
 
 
 # ----------------------------------------------------
@@ -103,7 +103,7 @@
     text = "He said 'Hello'"
     text = 'She replied "Hi"'
     text = "He said 'Python is \"great\"!'"
-    return text
+    return (text)
 
 
 # ----------------------------------------------------
@@ -114,7 +114,7 @@
     x = a + b * c
     x = a + (b * c)
     x = (a + b * c)
-    return x
+    return (x)
 
 
 # ----------------------------------------------------
```
