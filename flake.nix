{
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    poetry2nix.url = "github:nix-community/poetry2nix";
  };

  outputs = {
    self,
    nixpkgs,
    poetry2nix,
    ...
  }: let
    defaultSystems = [
      "x86_64-linux"
      "x86_64-darwin"
      "aarch64-linux"
      "aarch64-darwin"
    ];
    eachDefaultSystem = f:
      builtins.listToAttrs (map (system: {
          name = system;
          value = f system;
        })
        defaultSystems);
  in {
    packages = eachDefaultSystem (system: let
      pkgs = import nixpkgs {inherit system;};
      # Match Skills: newer wheel tags must not prevent evaluation.
      poetry2nixSource = pkgs.applyPatches {
        name = "poetry2nix-wheel-compat";
        src = poetry2nix;
        patches = [./nix/poetry2nix-wheel-arches.patch];
      };
      inherit (import poetry2nixSource {inherit pkgs;}) mkPoetryApplication defaultPoetryOverrides;
    in {
      default = mkPoetryApplication {
        projectDir = ./.;
        python = pkgs.python311;
        doCheck = false;
        preferWheels = true;
        overrides = [
          # Select wheels before the defaults attach source build hooks.
          (self: super: {
            aiohappyeyeballs = super.aiohappyeyeballs.override {preferWheel = true;};
            aiohttp = super.aiohttp.override {preferWheel = true;};
            aiosignal = super.aiosignal.override {preferWheel = true;};
            propcache = super.propcache.override {preferWheel = true;};
            yarl = super.yarl.override {preferWheel = true;};
          })
          (defaultPoetryOverrides.extend (self: super: {
            frozenlist = super.frozenlist.overridePythonAttrs (old: {
              buildInputs = (old.buildInputs or []) ++ [super.expandvars];
            });
          }))
        ];
      };
    });

    nixosModules.default = {
      config,
      lib,
      pkgs,
      ...
    }: let
      settingsFormat = pkgs.formats.keyValue {};
    in {
      options.academy.backend.jobs = with lib; {
        enable = mkEnableOption "Bootstrap Academy Jobs Microservice";
        environmentFiles = mkOption {
          type = types.listOf types.path;
        };
        settings = mkOption {
          inherit (settingsFormat) type;
        };
      };

      config = let
        cfg = config.academy.backend.jobs;
      in
        lib.mkIf cfg.enable {
          systemd.services = {
            academy-jobs = {
              wantedBy = ["multi-user.target"];
              serviceConfig = {
                User = "academy-jobs";
                Group = "academy-jobs";
                DynamicUser = true;
                EnvironmentFile = cfg.environmentFiles ++ [(settingsFormat.generate "config" cfg.settings)];
              };
              preStart = ''
                cd ${lib.fileset.toSource {
                  root = ./.;
                  fileset = lib.fileset.unions [
                    ./alembic
                    ./alembic.ini
                  ];
                }}
                ${self.packages.${pkgs.system}.default}/bin/alembic upgrade head
              '';
              script = ''
                ${self.packages.${pkgs.system}.default}/bin/api
              '';
            };
          };
        };
    };

    devShells = eachDefaultSystem (system: let
      pkgs = import nixpkgs {inherit system;};
    in {
      default = pkgs.mkShell {
        packages = with pkgs; [
          python311
          poetry
          poethepoet
          pyright
          python311.pkgs.greenlet
        ];
        shellHook = ''
          poe setup
          source .venv/bin/activate
        '';
      };
    });
  };
}
