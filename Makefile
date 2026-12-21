# Gói phụ trách: Gói A – nền tảng, tích hợp. Mọi lệnh chạy từ thư mục gốc repo, sau khi kích hoạt môi trường ảo.
PY ?= python
JOBS ?= 4

.PHONY: install test smoke tune main ablation extension scaling phs figures anim all clean

install:
	$(PY) -m pip install -e ".[dev,ompl]"

test:
	$(PY) -m pytest -q

smoke:            ## chạy thử toàn bộ pipeline (~1 phút) - mốc G2
	$(PY) -m ipp.bench.run configs/smoke.yaml --jobs $(JOBS)
	$(PY) -m ipp.analysis.make_figures results/smoke

tune:             ## tập chỉnh tham số (seed 0-9)
	$(PY) -m ipp.bench.run configs/tune.yaml --jobs $(JOBS)
	$(PY) -m ipp.analysis.make_figures results/tune

main:             ## thực nghiệm chính 50 lần/planner - ngày 3
	$(PY) -m ipp.bench.run configs/main.yaml --jobs $(JOBS)

ablation:
	$(PY) -m ipp.bench.run configs/ablation.yaml --jobs $(JOBS)

extension:
	$(PY) -m ipp.bench.run configs/extension.yaml --jobs $(JOBS)

scaling:          ## log-log + profiling
	$(PY) -m ipp.analysis.scaling --out results/scaling

phs:              ## kiểm chứng công thức informed sampling
	$(PY) -m ipp.analysis.phs_check --out results/phs

figures:          ## bảng + đồ thị cho chương 5
	$(PY) -m ipp.analysis.make_figures results/main
	-$(PY) -m ipp.analysis.make_figures results/ablation
	-$(PY) -m ipp.analysis.make_figures results/extension

anim:             ## animation cho video
	$(PY) -m ipp.viz.animate --planner informed --problem clutter --out video/irrt_clutter.mp4
	$(PY) -m ipp.viz.animate --planner rrt --problem clutter --out video/rrt_clutter.mp4
	$(PY) -m ipp.viz.animate --planner informed --problem wall --out video/irrt_wall.mp4

all: test main ablation extension scaling phs figures anim

clean:
	rm -rf results figures video .pytest_cache
