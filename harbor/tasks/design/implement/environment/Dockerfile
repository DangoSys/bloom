FROM bloom-buckyball:local
WORKDIR /workspace/buckyball

RUN test -d examples/designs/{target} \
    && rm -rf examples/designs/{target}/workloads \
              examples/designs/{target}/emu \
              examples/designs/{target}/top/arch \
    && if [ -d examples/designs/{target}/top/tapeout ]; then \
         find examples/designs/{target}/top/tapeout -type f -name '*.tcl' ! -name 'technology.tcl' ! -path '*/6_sdf_sim/*' ! -path '*/7_physical_verification/*' -delete; \
       fi \
    && rm -rf .git \
    && git init -q \
    && git add -A \
    && git -c user.name=Harbor -c user.email=harbor@localhost commit -qm baseline
