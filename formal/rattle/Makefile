.PHONY: prove
prove:
	test "$$(git -C ../../../rattle rev-parse HEAD)" = 3237c1496bb7566637d2bacf51c67d8c984d4e56
	test -x ../../../rattle/rattle/build/rattle
	test -x ../../../rattle/rattle/build/cargo/release/antt
	mkdir -p ../../build/rattle
	bazel build --symlink_prefix=../../build/rattle/bazel- //:ural
	install -m 755 ../../build/rattle/bazel-bin/ural ../../build/rattle/ural
	python3 check.py ../../build/rattle/ural

.PHONY: control-prove
control-prove:
	test "$$(git -C ../../../rattle rev-parse HEAD)" = 3237c1496bb7566637d2bacf51c67d8c984d4e56
	test -x ../../../rattle/rattle/build/rattle
	test -x ../../../rattle/rattle/build/cargo/release/antt
	mkdir -p ../../build/rattle
	bazel build --symlink_prefix=../../build/rattle/bazel- //control:control
	install -m 755 ../../build/rattle/bazel-bin/control/control ../../build/rattle/control
	python3 -B control/check.py ../../build/rattle/control

.PHONY: product-prove
product-prove:
	test "$$(git -C ../../../rattle rev-parse HEAD)" = 3237c1496bb7566637d2bacf51c67d8c984d4e56
	test -x ../../../rattle/rattle/build/rattle
	test -x ../../../rattle/rattle/build/cargo/release/antt
	mkdir -p ../../build/rattle
	bazel build --symlink_prefix=../../build/rattle/bazel- //product:product
	install -m 755 ../../build/rattle/bazel-bin/product/product ../../build/rattle/product
	python3 -B product/check.py ../../build/rattle/product
