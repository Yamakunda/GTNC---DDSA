# Mọi lệnh chạy từ thư mục gốc repo, sau khi kích hoạt môi trường ảo.
PY ?= python
JOBS ?= 4
GOI ?=

TESTS = $(if $(GOI),tests/goi_$(GOI),tests)

.PHONY: help report install test smoke tune main ablation extension vamp scaling phs check-results manifest figures anim all clean

help:             ## danh sách lệnh
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F ':.*## *' '{printf "  make %-15s %s\n", $$1, $$2}'

install:          ## cài gói và thư viện vào môi trường ảo đang bật
	$(PY) -m pip install -e ".[dev,ompl]"

test:             ## toàn bộ test; GOI=a|b|c|d để chạy test của một gói
	$(PY) -m pytest -q $(TESTS)

smoke:            ## chạy thử toàn bộ pipeline (~1 phút) - mốc G2
	$(PY) -m ipp.bench.run configs/smoke.yaml --jobs $(JOBS)
	$(PY) -m ipp.analysis.make_figures results/smoke

tune:             ## tập chỉnh tham số (seed 0-9)
	$(PY) -m ipp.bench.run configs/tune.yaml --jobs $(JOBS)
	$(PY) -m ipp.analysis.make_figures results/tune

main:             ## thực nghiệm chính 50 lần/planner - ngày 3
	$(PY) -m ipp.bench.run configs/main.yaml --jobs $(JOBS)

ablation:         ## cách lấy mẫu, tỉa cây, bán kính (gói C): cùng thời gian và cùng số vòng lặp
	$(PY) -m ipp.bench.run configs/ablation.yaml --jobs $(JOBS)
	$(PY) -m ipp.bench.run configs/ablation_iters.yaml --jobs $(JOBS)

extension:        ## BIT*, SORRT*, RRT* của OMPL (gói A)
	$(PY) -m ipp.bench.run configs/extension.yaml --jobs $(JOBS)

vamp:             ## Panda 7 bậc tự do với VAMP, mục 6.3 (gói A, cần pip install -e ".[vamp]")
	$(PY) -m ipp.bench.vamp_mbm run --results results/vamp

scaling:          ## log-log + profiling
	$(PY) -m ipp.analysis.scaling --out results/scaling

phs:              ## kiểm chứng công thức informed sampling
	$(PY) -m ipp.analysis.phs_check --out results/phs

check-results:    ## kiểm tra results/: đủ lần chạy, đường đi hợp lệ, chi phí >= c*, khớp scripts/results.manifest
	$(PY) -m ipp.bench.check $(DIRS)

manifest:         ## (gói A, sau khi chốt kết quả ngày 3) ghi scripts/results.manifest rồi commit file đó
	$(PY) -m ipp.bench.check --write results/main $(wildcard results/ablation) $(wildcard results/ablation_iters) \
	  $(wildcard results/extension)

figures:          ## bảng + đồ thị cho chương 5 (kiểm tra results/main trước)
	$(PY) -m ipp.bench.check results/main
	$(PY) -m ipp.analysis.make_figures results/main
	-$(PY) -m ipp.analysis.ablation $(wildcard results/ablation) $(wildcard results/ablation_iters)
	-$(PY) -m ipp.analysis.make_figures results/extension
	-$(PY) -m ipp.bench.vamp_mbm figures --results results/vamp --out figures/vamp
	-mkdir -p figures/scaling figures/phs && cp results/scaling/*.pdf figures/scaling/ && cp results/phs/*.pdf figures/phs/

anim:             ## animation cho video
	$(PY) -m ipp.viz.animate --planner informed --problem clutter --out video/irrt_clutter.mp4
	$(PY) -m ipp.viz.animate --planner rrt --problem clutter --out video/rrt_clutter.mp4
	$(PY) -m ipp.viz.animate --planner informed --problem wall --out video/irrt_wall.mp4

report:           ## biên dịch report/main.pdf (XeLaTeX)
	cd report && xelatex -interaction=nonstopmode -halt-on-error main && bibtex main \
	  && xelatex -interaction=nonstopmode -halt-on-error main && xelatex -interaction=nonstopmode -halt-on-error main

all:              ## chạy lại toàn bộ theo thứ tự
all: test main ablation extension scaling phs check-results figures anim

clean:            ## XÓA kết quả, hình và video đã sinh (giữ results/README.md)
	find results -mindepth 1 -maxdepth 1 ! -name README.md -exec rm -rf {} +
	rm -rf figures video .pytest_cache
