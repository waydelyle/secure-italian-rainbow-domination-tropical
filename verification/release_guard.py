#!/usr/bin/env python3
"""
Pure-stdlib runtime validation, strict parsing, non-blocking regular-file I/O,
raw-component POSIX path resolution, release integrity pinning, full PNG
structural validation, APFS inode containment, and atomic multi-figure dir_fd
publishing shared by verification/verify_all.py and figures/generate_figures.py.
"""
import sys

sys.dont_write_bytecode = True

import errno
import hashlib
import io
import json
import math
import os
import re
import secrets
import stat
import struct
import unicodedata
import zlib


EXPECTED_ZENODO_VERSION = "v1.0.1"
EXPECTED_CREATOR_NAME = "Lyle, Wayde"
EXPECTED_CREATOR_AFFILIATION = "Independent (Isle of Man)"
EXPECTED_CREATOR_ORCID = "0009-0002-3379-4540"

CANONICAL_FIGURES = (
    "c7_torus_rainbow2_and_italian.png",
    "secure_domination_and_grid_slopes.png",
)

CANONICAL_FIGURE_SIZES = {
    "c7_torus_rainbow2_and_italian.png": (1440, 960),
    "secure_domination_and_grid_slopes.png": (1440, 935),
}

CANONICAL_FIGURE_SHA256 = {
    "c7_torus_rainbow2_and_italian.png": "1636115e8379d993b94f3573d9fc1cde6ffd6b43c0170f493d1effaebbb89f76",
    "secure_domination_and_grid_slopes.png": "6d19422155b55196603edbb9543b677ab1b9258462531f58ddeb85f0702e98ff",
}

EXPECTED_CSV_HEADERS = (
    "family",
    "parameter",
    "graph",
    "prior_baseline",
    "prior_source",
    "exact_result",
    "outcome",
    "status",
    "witness_or_proof",
)

EXPECTED_REPO_DIRS = frozenset({
    "data",
    "figures",
    "paper",
    "verification",
    "witnesses",
})

MUTABLE_MANIFEST_FILES = (
    ".zenodo.json",
    "figures/generate_figures.py",
    "verification/release_guard.py",
    "verification/verify_all.py",
)

# Pinned v1.0.0 SHA-256 digests for all 185 immutable release inputs
# (including both canonical PNG figures, manuscript, data, C++ verifiers,
# and all 173 archived witnesses).
PINNED_IMMUTABLE_SHA256 = {
    ".gitignore": "7332a2abff6eb76d183dfa42d8ebf02e46308082fbc06ed2b3c3957a286b68a1",
    "LICENSE": "87139eeaa93ec7b45b301588027b7eac36bbdf2a43389ce15e93724649624c5b",
    "README.md": "099fc2ff9e18739b47603575a69b8ec8cd092a32519a190d6af28b86ca78357d",
    "data/c7_rainbow2_residues.json": "53bd1d89ae4d6365476d6c8d668c0747112989722d6b38c3aa96e428934ff883",
    "data/dead_end_ledger.csv": "a84d2c0f61563dbe02c023e75c9a1e58b771fd0337fee892a63946cb98d8eaf7",
    "data/grid_initial_values.json": "e73880f804b9beb0dedb416507c052126e0899abdccdfee397ace7883bdb4545",
    "figures/c7_torus_rainbow2_and_italian.png": "1636115e8379d993b94f3573d9fc1cde6ffd6b43c0170f493d1effaebbb89f76",
    "figures/secure_domination_and_grid_slopes.png": "6d19422155b55196603edbb9543b677ab1b9258462531f58ddeb85f0702e98ff",
    "paper/MANUSCRIPT.md": "59fb2858166182001b9da7fd4a240a237a00e9dd4b77a51d81d431a846db3eaa",
    "verification/verify_bnb_secure.cpp": "711e54b48e599d2a986b81fa2636f30a9a323892fd3b6c7bf06f4b957ca5ac66",
    "verification/verify_labeled_transfer.cpp": "072f247d92a7d010befecce53006530be151d89d28dac93dd0090a087ac509d9",
    "verification/verify_secure_transfer.cpp": "94564c3be37d9c268f751fce260c3bb830769c86ef18abe6cc8abd3ff069b060",
    "witnesses/gp_10_1.json": "0c8f6f2445b0cfcbe5a8de93b99033b9afe1eac30eecc5558944b84f55c78731",
    "witnesses/gp_10_2.json": "aec7fcf7ef78d4a9aa18819780cb373c63991a42dde5c6b4700f7badd6bc3146",
    "witnesses/gp_10_3.json": "ee57f8ac900a258c3f7cac261f4f3415e834ec8f7a02a34cff43637a6c2c820f",
    "witnesses/gp_11_1.json": "5cd167edbed66bfca815dcf777206c8d3e59d7f6c511986d5c2acf42433f8201",
    "witnesses/gp_11_2.json": "1f749ff0250c4fdffe3987d107a9b6713813309a6128594a9458f9ffd6921ee7",
    "witnesses/gp_11_3.json": "7edcb166a851b74a0d052bbccef2482d85380dbd63dd822f102a21c4b9643275",
    "witnesses/gp_12_1.json": "a55dd8b389fafa868b999207ff59ecae868b724a1bb5b69988f7da43f34d2755",
    "witnesses/gp_12_2.json": "4c0405f8cbc3842848a0df4b6932159f93811b863111e8a6be586008b0e85789",
    "witnesses/gp_12_3.json": "262b021ca5d7c7234a290db810002da5d5623a9d4ab4487174a9bedecefda653",
    "witnesses/gp_13_1.json": "69c2f302e911201c67bbe4b6758a6faffef459259f1f6003c0cfe107f87dde39",
    "witnesses/gp_13_2.json": "e237b8632a77a37a89de0e99fcfc151769e34b6815903f03375922a5f427c2d0",
    "witnesses/gp_13_3.json": "0e38d1de3c3afc0d4e2d5fb04077ed4a734983814531e54e01584f72fd967669",
    "witnesses/gp_14_1.json": "fb8e0689c58a4ca4058c401720f8c4cb34b628f2f612040c9a06fdb7142b6816",
    "witnesses/gp_14_2.json": "a65cab6f3415c3ce5cd6fe136e330b292005de88d419e8a4dc1c1fd1705a39e0",
    "witnesses/gp_14_3.json": "1e4cf25f87f92a99692e9579ad543c63816017567e61c84b667c50ee0b40c3ff",
    "witnesses/gp_15_1.json": "77890c8de6a2326a8857725761920ea696141733810a9b14e81d368289b8c586",
    "witnesses/gp_15_2.json": "1d0b7c2d816b537dcf13b6ea6c26b93569d3ff22359bc3b0f87781c2c145ec2b",
    "witnesses/gp_15_3.json": "5966480180710f808e1f59beffae5724aff2acc4f5f6864ee4ad1c2b6b698ab9",
    "witnesses/gp_16_1.json": "f99f594732437d0e9b8dfd2c04904541a8b8b140893c9bc50387817f2f4602a6",
    "witnesses/gp_16_2.json": "dea32afd5011bcb9da12cd6684600f4bfb8f66c5f3de0185a249a098cac8e175",
    "witnesses/gp_16_3.json": "554ef4fc4a4eeb915b3ad5d2e8ec72fab275252cb7b1b851d174f6fe97980b74",
    "witnesses/gp_17_1.json": "3fdee4011f84aaa7580345e698560e0bf281a77c9e730b191b9ebd6d8c194520",
    "witnesses/gp_17_2.json": "263559a006a101ac9925c735deebc49deb80210343176743ed82ea5d6750b0dd",
    "witnesses/gp_17_3.json": "05aa076e73562bf93564d02f909d190f21b817bb160317208c57ce90e1edca82",
    "witnesses/gp_18_1.json": "74ee8752837a64d1e7868451c3489dd39a82b85c071c6ca6aae97f0bb6746fb5",
    "witnesses/gp_18_2.json": "fa1d2201651d09f7a6d87ae245a035ed740118f2e102a102c448a2acda8e1a6a",
    "witnesses/gp_18_3.json": "7bdbce8216a6812f75e96ae7a8349d4d7cc97186df97a1eeaef77e8df73180c6",
    "witnesses/gp_19_1.json": "8f08ab58688b80d1133e1aaf753645ca82db32298633cdf18b792db56c025c6a",
    "witnesses/gp_19_2.json": "de0e70ba936558df29b4745e1e59a75d3268a8cfb078a5af60e43eeccb933249",
    "witnesses/gp_19_3.json": "5652dc2d72583b0a4bbb919b26d28f31e53c07e250cdfe83f0a9179a46ab9019",
    "witnesses/gp_20_1.json": "1dd2a8872a1a4758ff7866a689ecd0e71cafc6863c95fc9b8ca7bd2086c3f9e2",
    "witnesses/gp_20_2.json": "5b632164dc485d0ce6925dfc6e5e62d7ee533198f4445075a156d2f67ddd4861",
    "witnesses/gp_20_3.json": "a654fc874f3d613f9e144ea463eba20cd4b5df6d730741f46a7ba70c35a44a91",
    "witnesses/gp_21_2.json": "1fe2e3eaaaed7e34523925b7ed38b581b21ccb0a4fcab71159c26f293f37abe1",
    "witnesses/gp_21_3.json": "81ce346c959717f2f6f04b99ce016b26923e3f52452d70c3ff2fdb88b3450752",
    "witnesses/gp_22_2.json": "a4d837100df186a46781c5141035d4946cf1c5a70b94d401a250160383fad873",
    "witnesses/gp_22_3.json": "3ade1a8e767e33b037a0bd08e98b3808d0b856efdeb895033cd23029490a4eff",
    "witnesses/gp_23_2.json": "3b6bfe8b1fba684a148a399cb43bb26928fc59c6ab74e6eecaa8f755c572fecc",
    "witnesses/gp_23_3.json": "0b69d5915fabafa37cdf1b470f929d960c70de3a9ee1d3ccb4bea5b0d9f6f8b3",
    "witnesses/gp_24_2.json": "11af9eac576217e5a3b5f629d0acc40f16394dc2931e94c0a93ab4105de89d36",
    "witnesses/gp_24_3.json": "c3f830b2e06cf92a9d3c1e1a3bfb9334fcc5c39b128e7485e1b0f2c1f84ed3ff",
    "witnesses/gp_25_2.json": "88130c82a2957f98c5326fb18ad1e7e9243393dadb6585945d7799f04728b0fe",
    "witnesses/gp_25_3.json": "056b3bae1998595513cd856093ba1e08f1fa175e9774ea45edc35be88f7bf619",
    "witnesses/gp_26_3.json": "3512e8424edb6476008f37283ca09522ba5db7fd42297306feeb257e88dd56e6",
    "witnesses/gp_27_3.json": "f2da5152dcc8f28dbb0314ee7e196b4da170ea4cf7b52dc261b5166bcfb80995",
    "witnesses/gp_28_3.json": "f05051a4f54971c05382f53dd4fe57461c761081521a8bf732280fdbefece8fd",
    "witnesses/gp_29_3.json": "591c91eaebbd970fca153698a35347db4e55c521610ba1af47cb1f573e6f0a2d",
    "witnesses/gp_30_2.json": "edb95ad1048f3e1be6a447cb2aef9c0b7bd205c4a9113236145945f5093616a4",
    "witnesses/gp_30_3.json": "c52783f71cbbed1656eb4e49f6e4f0db93d3a095ef2d12ebb484df5fa93f7e71",
    "witnesses/gp_35_2.json": "a3f4a10e7c49aee87dce9b441e655dbdc7a788ca7895ee964edb43f36412fa25",
    "witnesses/gp_35_3.json": "9f8b737e06389dc448be4f235aebc10b45078c6123a952bc5dd4d2f2217b1e74",
    "witnesses/gp_40_2.json": "738d14cfd985dea8fec0cb675e074bd7ade435bd90561e6e9a0dc011e17a4661",
    "witnesses/gp_40_3.json": "d36aab7a86d3a370df8a79efc5e54becc78a13811c4a314c443df310d1138e5d",
    "witnesses/gp_45_2.json": "004fef7be642d6220d722d0d0d9d870a2dc98b2a4732e7f48d35d77221ab3981",
    "witnesses/gp_45_3.json": "350469fd5053ead69bbf4302bfef3177f89f1cb989ed3d14d21a5bea8a467cf6",
    "witnesses/gp_4_1.json": "375cc8fce7b34406db546ee09cf3f387432146ad396e02187500e1059fa39b67",
    "witnesses/gp_50_2.json": "1fe1eb48d738efccd7210e8031e62a8238d07f2a02db9eb23642bbe782c7ffc8",
    "witnesses/gp_50_3.json": "29c3c13975846bfd293a0361659d39e8f3831ff1272b71e4c7f6b8e7c5bcc60c",
    "witnesses/gp_55_2.json": "73d0afe4fcbdc4dce0e80268180f66d166059bbec57732a607205c13552c60a0",
    "witnesses/gp_55_3.json": "3ee563d718eb2363b999c544b52e71823ff11b7b2171cde646199bb477cfbeef",
    "witnesses/gp_5_1.json": "0c8bb9242cf6c53e02f6effa915f855411fe07d1f54c205c1f050094d00427c8",
    "witnesses/gp_5_2.json": "7f80203284389da31b59364ed378924f53fee87770e9067caee3ce73c386ea12",
    "witnesses/gp_60_2.json": "895c3b04c380e1a79223e954d8f76434a64952c1fdab55b37a0e1ea76cf2547b",
    "witnesses/gp_65_2.json": "5637c2328ce633a94b767c8aef9fd592c2907d9598bf0ea9b92c6b1e487892ab",
    "witnesses/gp_6_1.json": "35a1d2d74318d1f1065e987d438859be153fa1a35a7db925ebc9a8fa9939caeb",
    "witnesses/gp_6_2.json": "5489638a04720c92feb6d6d3e1b03c9a860cb5985a95a6ca510bb176e804cd0a",
    "witnesses/gp_70_2.json": "4418ebecf8af8c9a816a4473fb466b24580240065cc6bdc1f815581cd8b9a6d1",
    "witnesses/gp_75_2.json": "e2d87ab60e05d04f027ca37d0479c2f8c3a12437cbd486ca5c17f0996b04f87b",
    "witnesses/gp_7_1.json": "16fa51952bf18d1527491d82ffbbcdb7060a5b67801fd28ace414d3edb41d466",
    "witnesses/gp_7_2.json": "94ef5d0cd999e8c33c107b0411bd75912c0395cc916248a7f216cde43b3b08a7",
    "witnesses/gp_7_3.json": "5bdd101eab6a50fd07f85db802be90f57be5d253340c250206e021ea3d709d73",
    "witnesses/gp_80_2.json": "36b89ad861f7de61f4a19fc88d9a8c9c7b334b4beec99079503f96c0ac46c21b",
    "witnesses/gp_85_2.json": "40187c45ee7c431255626f9b768fd7ed325d7f93907c49c52b39c6c42c7cf27c",
    "witnesses/gp_8_1.json": "c6299af903aa8e3a7dc753c94bbedb979e87d753cfa4f4af4e124466555df42e",
    "witnesses/gp_8_2.json": "8b7fa4e8f487c226c04a3f5f168f502811523f6aef3f133782b6209c5bf8983a",
    "witnesses/gp_8_3.json": "c202d3290ae6b0d14aa0ce5d379bcbe77910a2f20a6c85f24760c772ce12fd16",
    "witnesses/gp_90_2.json": "f16da9acec2e98c220b7544812f1e4bbdbe4016446170c0556d644dc9ca7b79a",
    "witnesses/gp_9_1.json": "22a3c43c30d0fc3651506a16bb326f00d597ec3cc39bf26847c52925bfa6bfed",
    "witnesses/gp_9_2.json": "ed9033750cfbbdff69d7c141c165838c17d6b87b6d960ad58de94ea97f70f0bb",
    "witnesses/gp_9_3.json": "3997616a521ef4d266554611e822f59d7a141cc7555e18d2bf2f2d063576cfd5",
    "witnesses/italian_grid_4x12.json": "27f855a134c2f0e9f8d64d6c0396cb57988fee2187a1b116cd4a5e50e900d072",
    "witnesses/italian_grid_4x5.json": "c2df4e70ed5c2fb64cb04f7a2401dd5feaebfbcd06c0afb2588df107894d5161",
    "witnesses/italian_grid_5x17.json": "c9f55b269a4387ace82213e0d1a80790b593021bb69e27a96f2a638680be3e16",
    "witnesses/italian_grid_6x39.json": "90f72c6fdcb5fa24632e3c1c0b854021436ffa292853b5b50bd546296b333574",
    "witnesses/italian_grid_7x37.json": "b430bea92da72af202be9bf92c98e31b298c4d5360637a869401119175a8616e",
    "witnesses/italian_grid_8x49.json": "f4b08d968e7ebc6b08695c673169bd0297977bbb58af5110ef54ca159fe6a421",
    "witnesses/italian_torus_7x10.json": "42ee1a03e8866cdfed7a4069cd3f5b937e46b69b2f7f6887b2322205b5ef1de0",
    "witnesses/italian_torus_7x11.json": "bca2e0bbe87b70ff3e739f34226c5f58fd51705e1a49dcedceb5f4c136a4ce2b",
    "witnesses/italian_torus_7x12.json": "2ffa7b3fefdfc92849352f2d3f636b270c76d17fe4e3d7b15f28d42b9d93859c",
    "witnesses/italian_torus_7x13.json": "9117056fd000ff8e43227a10e25722f34461d53206c2418ebc261f51e6709da6",
    "witnesses/italian_torus_7x14.json": "1d14d2646e278a21b6dd87fc9f8117127a4dac624e8299261b8321c29d06127b",
    "witnesses/italian_torus_7x15.json": "4ccc628c8ca7c814f6fe6c7969403cea1f6e1010d1c6257e47863ad7259f0490",
    "witnesses/italian_torus_7x16.json": "b40236f912d5a8a44406e178aaa092de26f3eef8d7e4fd0e9de55b7f79a3c3ee",
    "witnesses/italian_torus_7x17.json": "125b3eabaf74fa1e3d82e5969e0ac6dc9f46f079b196271d58a803d0e7e0a135",
    "witnesses/italian_torus_7x18.json": "e8f871a270388df18db53f39d7aebfa95172617ea2700bdebe61fcacc98243ba",
    "witnesses/italian_torus_7x3.json": "b7f44971a8077db58ccf17a373443ac72016d57de75a1fb396cc2cbf65f720b6",
    "witnesses/italian_torus_7x4.json": "dd0d79c8393ec4245b3d40fb8ff7b69846a303b26ffd32f4c3923e9e37a89f00",
    "witnesses/italian_torus_7x5.json": "32d3527a03511c5e0e7b903b7edcce1166f125cc0c634fbab0680d29fbcedccb",
    "witnesses/italian_torus_7x6.json": "789b5449e965af48ae27472aa0997bd9e53f78841846e80b227a422d605012dc",
    "witnesses/italian_torus_7x7.json": "94bffc174a7a47c9adb3cbaf82035fe0f2ae02fcb70b97ce8869f6f4f482b4b4",
    "witnesses/italian_torus_7x8.json": "cacf6eca05d377d8166fbeb00e28f12c0ed917a8a1497aeec77a28c567b89706",
    "witnesses/italian_torus_7x9.json": "1bf4e14288d7560e32c85f8857fe9be61bcc59309e3e5cf614661551b2513a54",
    "witnesses/rainbow2_c7_anchor143155_n10.json": "6b27b31fd77e344f606d53da62e897b3bfaa127bf42985d81a81279db188dab1",
    "witnesses/rainbow2_c7_anchor143155_n11.json": "9ec4b3717e4d3f3de72c3c45cbbc71b53909f2cd7e26fdef3e87b21609771277",
    "witnesses/rainbow2_c7_anchor143155_n12.json": "4d54c80281bc1f5204507f5571b53f0a8a32d7441efb1848f8a49446580ea9af",
    "witnesses/rainbow2_c7_anchor143155_n13.json": "77e9a81814ab913ae2b037f8038e86b3ba211857fdb965b0a4eb4e6dce2e3a98",
    "witnesses/rainbow2_c7_anchor143155_n14.json": "24afbcb4e8159906b9d7fa202578089e2fff52fffeebca08e4760d2be6ea06f8",
    "witnesses/rainbow2_c7_anchor143155_n15.json": "cab0bbeba38080b0be9125388cce8dbcafaf37e9c60261e5b0ae91369c21a67d",
    "witnesses/rainbow2_c7_anchor143155_n16.json": "342a709dc77686847580b889a65895f127d197b4b4cd89f5bdc5498edfd833fb",
    "witnesses/rainbow2_c7_anchor143155_n17.json": "901a130f1f99f0098a83f408c93f48a13322f5d55206addf8fa14183c9dd3ac7",
    "witnesses/rainbow2_c7_anchor143155_n18.json": "1ffea5959e9d2a425de8ad349db9308e5df3566e423de8023572d8d113fd37cf",
    "witnesses/rainbow2_c7_anchor143155_n19.json": "9683c7605393e3dbdbb8ed78d0b0c76edc5581a59022614b778c6e6422059f64",
    "witnesses/rainbow2_c7_anchor143155_n20.json": "fb38c7326f6444229bbe361b4eb37c67ea4c6c02e0f372863b8450fdb7c3de7c",
    "witnesses/rainbow2_c7_anchor143155_n21.json": "3941b6f5cf3e58070c81ea47fb8b7adb5291664bf4072bf27ef6a14ef77902e5",
    "witnesses/rainbow2_c7_anchor143155_n22.json": "decbfc2237ebaeb97341cb99f856e52eaf0b421533d20839616d5f41fa45d024",
    "witnesses/rainbow2_c7_anchor143155_n23.json": "b42cbc0bb9b4fa0fd4cebe56ef5ec0d258d61001a84679ef21ef62f67314cf2c",
    "witnesses/rainbow2_c7_anchor143155_n24.json": "084fe28117b4bbf90cd7cd807c53009c58a093827c3594e0ee95051b6283b8fb",
    "witnesses/rainbow2_c7_anchor143155_n25.json": "1347648f39719d984c2da04a9e12d0f8258ce7205eb1de6c25e2f0804bf14fb7",
    "witnesses/rainbow2_c7_anchor143155_n26.json": "4e2df2192cb47c3e81924ab79d6ff07e79551c6c4659cc691b2b2fd8cb5c422a",
    "witnesses/rainbow2_c7_anchor143155_n27.json": "18ad920b346c720d03fa87a7c81458bbadb348a390619b4f602acc2172d7bdf6",
    "witnesses/rainbow2_c7_anchor143155_n28.json": "b9253b356c195dfc6d11aa0a144775a8ed3a20bde31f5b4966c179b07ac04079",
    "witnesses/rainbow2_c7_anchor143155_n29.json": "9bd96f66f2de2056dff24ab6b886e11ed56b61a4c1af25f0c0880915044bb856",
    "witnesses/rainbow2_c7_anchor143155_n3.json": "12604595fd3223ef347837a92906dd8c3a4b97770b25098e957a30b2b1a9ccf1",
    "witnesses/rainbow2_c7_anchor143155_n30.json": "01839c5986042c27e48b60f9a3a3e18d23a4282a32f61fcb91b9e85dd4955f54",
    "witnesses/rainbow2_c7_anchor143155_n4.json": "bdbf0902615e4483b32e673945950f34ac15bb6ee846f9cf656baa8b9098db9a",
    "witnesses/rainbow2_c7_anchor143155_n5.json": "25b63f500793667a2d2f87d82f29703c11bd9b2737a609de8494f26339d4db98",
    "witnesses/rainbow2_c7_anchor143155_n6.json": "27c6f254791fb96827632309a2500801427a8bed0e698ab22e8735969d74d71f",
    "witnesses/rainbow2_c7_anchor143155_n7.json": "0ce91e07917d670d36d090b06d94f413014340b0c9ebb9a0182f1d896886511a",
    "witnesses/rainbow2_c7_anchor143155_n8.json": "a34f9a99f9973e4eb786127c3ff3008abee1d4b0e3ecbceb806be075644f3945",
    "witnesses/rainbow2_c7_anchor143155_n9.json": "abeb09eeaf799d66d7d3909cbcb9a3b793878a91231c57b24722ad87f60705a7",
    "witnesses/rainbow2_grid_4x5.json": "1bf3370ec3aefbd2827fc758a73c0d1ce79cb6818d39aee61ce3ed648f3ddf5f",
    "witnesses/rainbow2_torus_4x6.json": "b9d298ff58b802e43e1b1548286fec50472702018039bff8d0e06becb8d7a452",
    "witnesses/rainbow2_torus_7x14.json": "1db76b4adc0716a33ed8f53196d371c619fc6ed59b0340e96c4af07ef660e3fb",
    "witnesses/rainbow2_torus_7x25.json": "1347648f39719d984c2da04a9e12d0f8258ce7205eb1de6c25e2f0804bf14fb7",
    "witnesses/rainbow2_torus_7x28.json": "b9253b356c195dfc6d11aa0a144775a8ed3a20bde31f5b4966c179b07ac04079",
    "witnesses/secure_cylinder_4x10.json": "9d0b695328dc0fc0023f1ba6a014d342480d03a92fe18b238176c0c531df3fec",
    "witnesses/secure_cylinder_4x11.json": "dde961851cd97071bbf09b6c45b2b4fdf5df9fff049fbeced183ff6ff305ea44",
    "witnesses/secure_cylinder_4x12.json": "ee4b390d609db88fc9d9a41d7eaeb5d63a9dbb4225b60983acfeff3e4fe70b7d",
    "witnesses/secure_cylinder_4x4.json": "8aded51eb80750c429f8851445e55e01e5cc53a75f44923a290dd1a52d3871a6",
    "witnesses/secure_cylinder_4x5.json": "aa572e2581633fd98ecfef1345309278c24a189c3ff18282d1a5b3cab06811a6",
    "witnesses/secure_cylinder_4x6.json": "b0ebb56b61cbb0ff74d5f978bfd6dd9bc9e9c2fc4a4e5a8d73519334d048debb",
    "witnesses/secure_cylinder_4x7.json": "3b9805c69fd9a6d11b5fd3ad366e78b44503511d2a53aa0bb59c7f9c1e958d09",
    "witnesses/secure_cylinder_4x8.json": "fa313700392e7bd65d485a53f1df62c223d0152b06ca993e6e68904fbfcaee01",
    "witnesses/secure_cylinder_4x9.json": "5853a4345c1b569f5404926828b7bca1153aaf131e069d2e69434be7c17188f7",
    "witnesses/secure_grid_3x10.json": "9dd1c6a04f98ecdc863f04158275117f637a6dca02b4eee9651c616cc1884fca",
    "witnesses/secure_grid_3x11.json": "b05d483bd490a669f63d1057eb604c890643443a957860c071f469e050332580",
    "witnesses/secure_grid_3x7.json": "b9edf5544d973517e9e2c7ff33285739cb4b94c4c2096688198c3b8799ae31d7",
    "witnesses/secure_grid_3x8.json": "549bc79bfdcda9897c554464a882287ccaf249b7a6fb634972a6eec1a56061f1",
    "witnesses/secure_grid_3x9.json": "a74af425fa13ea75c1212b1b81e0cc456b58afcb00c0cb3ab9bfeeb42a5f1c7d",
    "witnesses/secure_grid_4x12.json": "ab3a1317bb0d6b20ca53a3351dc064361c62d6bbd28977e94baf938a6c0ec6f7",
    "witnesses/secure_grid_4x13.json": "b68dcfb2b5d998a3a8631ff5d3b656dec166e6e88572e10e3ea0cd1f36dbab4f",
    "witnesses/secure_grid_4x14.json": "652bd7d17b61c462c8cee268f3b9e2faa9f1bd380e03b630f5f56a0533ac8d4f",
    "witnesses/secure_grid_4x15.json": "ec025565966edb328ec822d670b2fbedf3f866feb551c3aa3fa27680357f6943",
    "witnesses/secure_grid_4x20.json": "4779933d7f372cb86fabea24bf8d9f56a0cf6722ff0b091ef68b78f0183e0f01",
    "witnesses/secure_grid_4x21.json": "a6956f6e9f5b631e997f02cb1a8cedfac197a376d1a81f18d5418aa85b410239",
    "witnesses/secure_grid_4x22.json": "e55b908e20328ece950a4be573034d22b06306ac87b99c7c2084c5bf9bd596da",
    "witnesses/secure_grid_4x3.json": "e4a5ea7cd486a38ab11db340bc4e30337fe9736f0ac54e203f54a535b7d511ca",
    "witnesses/secure_grid_4x4.json": "1baa7a273bb8733662dfb27cedac9c7fd2101b308dc585a9a8e1fe421d8118a3",
    "witnesses/secure_grid_4x5.json": "e1b817db2cc5ef844860037041d8a1db9ee18d59a070bca57da31ff757479357",
    "witnesses/secure_grid_4x6.json": "45fb1ee4ad47e4474f7f871a798d13d579bce6fbf6295d7568e6db848bb0f742",
    "witnesses/secure_grid_4x9.json": "92e495ae1ed4f1fc8f5c2767e37888e9a40d2521ae56c0772c995ef86b82bafb",
    "witnesses/secure_hypercube_Q4.json": "53bbd2f767bb975905ec137d04153c93ee1a79850fe2e3b0a56dcb793abb4c6c",
    "witnesses/secure_torus_4x10.json": "4a2d5c3f4e88a300e65ec9ae8b5294ce5f9976ab4f9955f9daa1352325bff19e",
    "witnesses/secure_torus_4x11.json": "97284d4212c21b85a1b962705c8a96d8e784cd58336419fb78f8ec8c338ca8be",
    "witnesses/secure_torus_4x12.json": "bce451a1bad4f71b83816b7b8406cbf36d2241716117785c1d51b0bb812df350",
    "witnesses/secure_torus_4x13.json": "fa2acbf6d10c0ea4631e2fe926185535a6d1960137e4c3890d3cf3772cd8be20",
    "witnesses/secure_torus_4x14.json": "585023c9ab30d63958a673e9d7377e7312312e04b228d1ede3e743a8f383e142",
    "witnesses/secure_torus_4x4.json": "2945f960cdb4226c6cf34cbc8e24b095a05c5e7fdeb63ed374561ea4ced493e4",
    "witnesses/secure_torus_4x5.json": "dbf7a0465454e56d54c7a54812d65965e7020f16ef8ce7308f81d2ede7de71c1",
    "witnesses/secure_torus_4x6.json": "a8e770f165b88e4f95ecd1732dffdb079a3e36f91ef2c04bf51543c083a4bfd3",
    "witnesses/secure_torus_4x7.json": "221953f4fa0905e9a57a21b960f7f31f1f2f306e3ea8ec5abf37917430194e96",
    "witnesses/secure_torus_4x8.json": "a2ce4602ed25a38b312aa2e6896e9bf07e01bb411c688233512addfcac23660d",
    "witnesses/secure_torus_4x9.json": "0d5d9db9b92066eb258b74fa571769126063ff76359f8aa28ac66561e8d52cb6",
}

EXPECTED_MANIFEST_FILES = tuple(sorted(set(PINNED_IMMUTABLE_SHA256) | set(MUTABLE_MANIFEST_FILES)))
EXPECTED_REPO_FILES = tuple(sorted(set(EXPECTED_MANIFEST_FILES) | {"SHA256SUMS"}))

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_PNG_DIM = 8192
MAX_PNG_PIXELS = 16_777_216
MAX_PNG_DECOMPRESSED_BYTES = 64_000_000
MAX_CANONICAL_PNG_BYTES = 250_000
MAX_DIGIT_LIMIT = 1000

_STRICT_INT_RE = re.compile(r"\A-?(?:0|[1-9][0-9]*)\Z")
_STRICT_FRAC_RE = re.compile(r"\A(-?(?:0|[1-9][0-9]*))(?:/([1-9][0-9]*))?\Z")
_STRICT_DEC_RE = re.compile(r"\A-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?\Z")
_SHA256_LINE_RE = re.compile(r"\A([0-9a-f]{64})  ([^\x00\r\n]+)\Z")
_ORCID_RE = re.compile(r"\A[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]\Z")
_SEMVER_TAG_RE = re.compile(r"\Av[0-9]+\.[0-9]+\.[0-9]+\Z")
_PNG_CHUNK_TYPE_RE = re.compile(rb"\A[A-Za-z]{4}\Z")
_CLEAN_PNG_LEAF_RE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._-]*\.png\Z")
_GIT_HEAD_RE = re.compile(r"\A(?:ref: [^\x00\r\n]+|[0-9a-f]{40}|[0-9a-f]{64})\Z")

_UNSUPPORTED_DIR_FSYNC_ERRNOS = frozenset({
    errno.EINVAL,
    errno.ENOTSUP,
    errno.EOPNOTSUPP,
})

_ADAM7_PASSES = (
    (0, 0, 8, 8),
    (4, 0, 8, 8),
    (0, 4, 4, 8),
    (2, 0, 4, 4),
    (0, 2, 2, 4),
    (1, 0, 2, 2),
    (0, 1, 1, 2),
)

_PNG_COLOR_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
_PNG_VALID_BIT_DEPTHS = {
    0: frozenset({1, 2, 4, 8, 16}),
    2: frozenset({8, 16}),
    3: frozenset({1, 2, 4, 8}),
    4: frozenset({8, 16}),
    6: frozenset({8, 16}),
}


# ==============================================================================
# 1. Always-On Strict Exact Type & Numeric Bound Validators
# ==============================================================================
def _require_label(name):
    if type(name) is not str or len(name) == 0:
        raise TypeError("Field name must be a non-empty exact str")
    return name


def require_bool(val, name):
    _require_label(name)
    if type(val) is not bool:
        raise TypeError(f"{name} must be exact bool, got {type(val).__name__}")
    return val


def require_int(val, name, lo=None, hi=None, max_digits=None):
    _require_label(name)
    if lo is not None and type(lo) is not int:
        raise TypeError(f"{name} lower bound lo must be exact int or None")
    if hi is not None and type(hi) is not int:
        raise TypeError(f"{name} upper bound hi must be exact int or None")
    if lo is not None and hi is not None and lo > hi:
        raise ValueError(f"{name} invalid bounds: lo > hi")
    if max_digits is not None:
        if type(max_digits) is not int:
            raise TypeError(f"{name} max_digits must be exact int or None")
        if max_digits < 1 or max_digits > MAX_DIGIT_LIMIT:
            raise ValueError(f"{name} max_digits out of range [1, {MAX_DIGIT_LIMIT}]")
    if type(val) is not int:
        raise TypeError(f"{name} must be exact int, got {type(val).__name__}")
    if max_digits is not None and abs(val) >= (10 ** max_digits):
        raise ValueError(f"{name} exceeds {max_digits}-digit base-10 bound")
    if lo is not None and val < lo:
        raise ValueError(f"{name} is below lower bound {lo}")
    if hi is not None and val > hi:
        raise ValueError(f"{name} exceeds upper bound {hi}")
    return val


def require_finite_real(val, name, lo=None, hi=None, max_digits=None):
    _require_label(name)
    if max_digits is not None:
        if type(max_digits) is not int:
            raise TypeError(f"{name} max_digits must be exact int or None")
        if max_digits < 1 or max_digits > MAX_DIGIT_LIMIT:
            raise ValueError(f"{name} max_digits out of range [1, {MAX_DIGIT_LIMIT}]")
    for bname, bval in (("lo", lo), ("hi", hi)):
        if bval is None:
            continue
        if type(bval) not in (int, float):
            raise TypeError(f"{name} bound {bname} must be exact int, float, or None")
        if type(bval) is int and abs(bval) >= (10 ** 300):
            raise ValueError(f"{name} bound {bname} exceeds finite float range")
        if type(bval) is float and not math.isfinite(bval):
            raise ValueError(f"{name} bound {bname} must be finite")
    if lo is not None and hi is not None and lo > hi:
        raise ValueError(f"{name} invalid bounds: lo > hi")
    if type(val) not in (int, float):
        raise TypeError(f"{name} must be exact int or float, got {type(val).__name__}")
    if type(val) is int:
        digit_cap = max_digits if max_digits is not None else 300
        if abs(val) >= (10 ** digit_cap):
            raise ValueError(f"{name} exceeds {digit_cap}-digit base-10 bound")
    try:
        fval = float(val)
    except OverflowError as exc:
        raise ValueError(f"{name} overflows finite float") from exc
    if not math.isfinite(fval):
        raise ValueError(f"{name} must be finite (no NaN or Inf)")
    if lo is not None and fval < float(lo):
        raise ValueError(f"{name} is below lower bound {lo}")
    if hi is not None and fval > float(hi):
        raise ValueError(f"{name} exceeds upper bound {hi}")
    return fval


def require_str(val, name, min_len=0, max_len=None):
    _require_label(name)
    require_int(min_len, f"{name}.min_len", lo=0, max_digits=9)
    if max_len is not None:
        require_int(max_len, f"{name}.max_len", lo=min_len, max_digits=9)
    if type(val) is not str:
        raise TypeError(f"{name} must be exact str, got {type(val).__name__}")
    if len(val) < min_len:
        raise ValueError(f"{name} length {len(val)} < {min_len}")
    if max_len is not None and len(val) > max_len:
        raise ValueError(f"{name} length {len(val)} > {max_len}")
    return val


def require_bytes(val, name, min_len=0, max_len=None):
    _require_label(name)
    require_int(min_len, f"{name}.min_len", lo=0, max_digits=9)
    if max_len is not None:
        require_int(max_len, f"{name}.max_len", lo=min_len, max_digits=10)
    if type(val) is not bytes:
        raise TypeError(f"{name} must be exact bytes, got {type(val).__name__}")
    if len(val) < min_len:
        raise ValueError(f"{name} byte length {len(val)} < {min_len}")
    if max_len is not None and len(val) > max_len:
        raise ValueError(f"{name} byte length {len(val)} > {max_len}")
    return val


def require_list(val, name, min_len=0, max_len=None):
    _require_label(name)
    require_int(min_len, f"{name}.min_len", lo=0, max_digits=9)
    if max_len is not None:
        require_int(max_len, f"{name}.max_len", lo=min_len, max_digits=9)
    if type(val) is not list:
        raise TypeError(f"{name} must be exact list, got {type(val).__name__}")
    if len(val) < min_len:
        raise ValueError(f"{name} length {len(val)} < {min_len}")
    if max_len is not None and len(val) > max_len:
        raise ValueError(f"{name} length {len(val)} > {max_len}")
    return val


def require_tuple(val, name, min_len=0, max_len=None):
    _require_label(name)
    require_int(min_len, f"{name}.min_len", lo=0, max_digits=9)
    if max_len is not None:
        require_int(max_len, f"{name}.max_len", lo=min_len, max_digits=9)
    if type(val) is not tuple:
        raise TypeError(f"{name} must be exact tuple, got {type(val).__name__}")
    if len(val) < min_len:
        raise ValueError(f"{name} length {len(val)} < {min_len}")
    if max_len is not None and len(val) > max_len:
        raise ValueError(f"{name} length {len(val)} > {max_len}")
    return val


def require_dict(val, name, min_len=0, max_len=None):
    _require_label(name)
    require_int(min_len, f"{name}.min_len", lo=0, max_digits=9)
    if max_len is not None:
        require_int(max_len, f"{name}.max_len", lo=min_len, max_digits=9)
    if type(val) is not dict:
        raise TypeError(f"{name} must be exact dict, got {type(val).__name__}")
    if len(val) < min_len:
        raise ValueError(f"{name} length {len(val)} < {min_len}")
    if max_len is not None and len(val) > max_len:
        raise ValueError(f"{name} length {len(val)} > {max_len}")
    return val


def require_int_sequence(seq, name, *, lo=None, hi=None, max_digits=None, min_len=0, max_len=None, exact_type=list):
    _require_label(name)
    if lo is not None:
        require_int(lo, f"{name}.lo")
    if hi is not None:
        require_int(hi, f"{name}.hi")
    if lo is not None and hi is not None and lo > hi:
        raise ValueError(f"{name}: lo ({lo}) > hi ({hi})")
    if max_digits is not None:
        require_int(max_digits, f"{name}.max_digits", lo=1, hi=MAX_DIGIT_LIMIT)
    if exact_type not in (list, tuple):
        raise TypeError("exact_type must be list or tuple")
    if exact_type is list:
        require_list(seq, name, min_len=min_len, max_len=max_len)
    else:
        require_tuple(seq, name, min_len=min_len, max_len=max_len)
    for idx, item in enumerate(seq):
        require_int(item, f"{name}[{idx}]", lo=lo, hi=hi, max_digits=max_digits)
    return seq


def require_real_sequence(seq, name, *, lo=None, hi=None, max_digits=None, min_len=0, max_len=None, exact_type=list):
    _require_label(name)
    if lo is not None:
        require_finite_real(lo, f"{name}.lo")
    if hi is not None:
        require_finite_real(hi, f"{name}.hi")
    if lo is not None and hi is not None and lo > hi:
        raise ValueError(f"{name}: lo ({lo}) > hi ({hi})")
    if max_digits is not None:
        require_int(max_digits, f"{name}.max_digits", lo=1, hi=MAX_DIGIT_LIMIT)
    if exact_type not in (list, tuple):
        raise TypeError("exact_type must be list or tuple")
    if exact_type is list:
        require_list(seq, name, min_len=min_len, max_len=max_len)
    else:
        require_tuple(seq, name, min_len=min_len, max_len=max_len)
    out = []
    for idx, item in enumerate(seq):
        out.append(require_finite_real(item, f"{name}[{idx}]", lo=lo, hi=hi, max_digits=max_digits))
    return out


def parse_strict_int(text, name, lo=None, hi=None, max_digits=18):
    require_str(text, name, min_len=1, max_len=max_digits + 2 if type(max_digits) is int else None)
    require_int(max_digits, f"{name}.max_digits", lo=1, hi=MAX_DIGIT_LIMIT)
    if _STRICT_INT_RE.fullmatch(text) is None:
        raise ValueError(f"{name} is not a strict base-10 integer string")
    digits = text[1:] if text.startswith("-") else text
    if len(digits) > max_digits:
        raise ValueError(f"{name} exceeds {max_digits}-digit base-10 bound")
    val = int(text)
    return require_int(val, name, lo=lo, hi=hi, max_digits=max_digits)


def parse_strict_fraction_str(text, name, max_digits=12):
    require_int(max_digits, f"{name}.max_digits", lo=1, hi=MAX_DIGIT_LIMIT)
    require_str(text, name, min_len=1, max_len=2 * max_digits + 3)
    m = _STRICT_FRAC_RE.fullmatch(text)
    if m is None:
        raise ValueError(f"{name} is not a strict integer or fraction string")
    num_s = m.group(1)
    den_s = m.group(2)
    num_digits = num_s[1:] if num_s.startswith("-") else num_s
    if len(num_digits) > max_digits:
        raise ValueError(f"{name} numerator exceeds {max_digits}-digit bound")
    num = int(num_s)
    if den_s is None:
        return (num, 1)
    if len(den_s) > max_digits:
        raise ValueError(f"{name} denominator exceeds {max_digits}-digit bound")
    den = int(den_s)
    return (num, den)


def parse_strict_decimal_str(text, name, max_digits=18):
    require_int(max_digits, f"{name}.max_digits", lo=1, hi=MAX_DIGIT_LIMIT)
    require_str(text, name, min_len=1, max_len=max_digits + 3)
    if _STRICT_DEC_RE.fullmatch(text) is None:
        raise ValueError(f"{name} is not a strict decimal string")
    body = text[1:] if text.startswith("-") else text
    digit_count = len(body.replace(".", ""))
    if digit_count > max_digits:
        raise ValueError(f"{name} exceeds {max_digits}-digit bound")
    val = float(text)
    if not math.isfinite(val):
        raise ValueError(f"{name} is not finite")
    return val


def python_subprocess_flags():
    flags = ["-B"]
    if sys.flags.optimize >= 2:
        flags.append("-OO")
    elif sys.flags.optimize == 1:
        flags.append("-O")
    if sys.flags.no_site:
        flags.append("-S")
    return flags


# ==============================================================================
# 2. Strict UTF-8 LF Decoding, Strict JSON, and Strict RFC-4180 CSV Parsers
# ==============================================================================
def decode_strict_utf8_lf(raw, name, *, max_bytes=16_000_000):
    require_int(max_bytes, "max_bytes", lo=0, hi=100_000_000)
    require_bytes(raw, name, min_len=0, max_len=max_bytes)
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{name} contains forbidden UTF-8 BOM")
    if b"\r" in raw:
        raise ValueError(f"{name} contains forbidden CR/CRLF line ending")
    if b"\x00" in raw:
        raise ValueError(f"{name} contains forbidden NUL byte")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{name} is not valid UTF-8") from exc
    if "\ufeff" in text:
        raise ValueError(f"{name} contains forbidden BOM character")
    for bad_sep, label in (("\u0085", "U+0085"), ("\u2028", "U+2028"), ("\u2029", "U+2029")):
        if bad_sep in text:
            raise ValueError(f"{name} contains forbidden line separator {label}")
    return text


def _check_json_nesting_depth(text, name, max_depth):
    _require_label(name)
    require_str(text, f"{name}.text")
    require_int(max_depth, f"{name}.max_depth", lo=1, hi=1024)
    depth = 0
    in_str = False
    escaped = False
    for ch in text:
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "{" or ch == "[":
                depth += 1
                if depth > max_depth:
                    raise ValueError(f"{name} exceeds maximum JSON nesting depth {max_depth}")
            elif ch == "}" or ch == "]":
                depth -= 1
                if depth < 0:
                    raise ValueError(f"{name} has unbalanced closing delimiter")


def parse_strict_json(source, name, *, max_bytes=16_000_000, max_depth=32, max_digits=18):
    _require_label(name)
    require_int(max_bytes, "max_bytes", lo=1, hi=100_000_000)
    require_int(max_depth, "max_depth", lo=1, hi=256)
    require_int(max_digits, "max_digits", lo=1, hi=MAX_DIGIT_LIMIT)
    if type(source) is bytes:
        text = decode_strict_utf8_lf(source, name, max_bytes=max_bytes)
    elif type(source) is str:
        raw = source.encode("utf-8", errors="strict")
        text = decode_strict_utf8_lf(raw, name, max_bytes=max_bytes)
    else:
        raise TypeError(f"{name} must be exact bytes or exact str")

    _check_json_nesting_depth(text, name, max_depth)

    def _reject_constant(token):
        raise ValueError(f"{name} contains forbidden JSON constant: {token}")

    def _strict_pairs(pairs):
        obj = {}
        for k, v in pairs:
            if type(k) is not str:
                raise ValueError(f"{name} contains non-string JSON object key")
            if k in obj:
                raise ValueError(f"{name} contains duplicate JSON object key: {k!r}")
            obj[k] = v
        return obj

    def _strict_int(token):
        digits = token[1:] if token.startswith("-") else token
        if len(digits) > max_digits:
            raise ValueError(f"{name} contains JSON integer exceeding {max_digits} digits")
        return int(token)

    def _strict_float(token):
        if len(token) > max_digits + 16:
            raise ValueError(f"{name} contains overlong JSON float token")
        val = float(token)
        if not math.isfinite(val):
            raise ValueError(f"{name} contains non-finite JSON float")
        return val

    try:
        return json.loads(
            text,
            parse_constant=_reject_constant,
            object_pairs_hook=_strict_pairs,
            parse_int=_strict_int,
            parse_float=_strict_float,
            strict=True,
        )
    except json.JSONDecodeError as exc:
        raise ValueError(f"{name} invalid JSON: {exc.msg}") from exc


def dumps_strict_json(obj, *, indent=None, sort_keys=False):
    if indent is not None:
        require_int(indent, "indent", lo=0, hi=16)
    require_bool(sort_keys, "sort_keys")
    return json.dumps(obj, indent=indent, sort_keys=sort_keys, allow_nan=False)


def _is_forbidden_csv_char(ch):
    code = ord(ch)
    if code < 0x20 or code == 0x7F or (0x80 <= code <= 0x9F):
        return True
    cat = unicodedata.category(ch)
    if cat in ("Cc", "Zl", "Zp"):
        return True
    return False


def _parse_single_csv_line(line, line_no, name):
    require_str(line, f"{name}.line", min_len=1)
    require_int(line_no, "line_no", lo=1, max_digits=9)
    fields = []
    n = len(line)
    i = 0
    while True:
        if i >= n:
            fields.append("")
            break
        if line[i] == '"':
            i += 1
            buf = []
            closed = False
            while i < n:
                ch = line[i]
                if ch == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        buf.append('"')
                        i += 2
                    else:
                        i += 1
                        closed = True
                        break
                else:
                    buf.append(ch)
                    i += 1
            if not closed:
                raise ValueError(f"{name} line {line_no}: unterminated quoted field or multiline cell")
            fields.append("".join(buf))
            if i == n:
                break
            if line[i] != ",":
                raise ValueError(f"{name} line {line_no}: unexpected character after closing quote")
            i += 1
        else:
            start = i
            while i < n and line[i] != ",":
                if line[i] == '"':
                    raise ValueError(f"{name} line {line_no}: bare quote in unquoted field")
                i += 1
            fields.append(line[start:i])
            if i == n:
                break
            i += 1
    return tuple(fields)


def parse_strict_csv(raw, name, *, expected_headers=None, max_bytes=4_000_000, reject_duplicate_rows=True):
    _require_label(name)
    require_int(max_bytes, "max_bytes", lo=1, hi=50_000_000)
    require_bool(reject_duplicate_rows, "reject_duplicate_rows")
    if expected_headers is not None:
        require_tuple(expected_headers, "expected_headers", min_len=1, max_len=256)
        for idx, h in enumerate(expected_headers):
            require_str(h, f"expected_headers[{idx}]", min_len=1, max_len=256)

    text = decode_strict_utf8_lf(raw, name, max_bytes=max_bytes)
    if len(text) == 0:
        raise ValueError(f"{name} CSV is empty")
    if not text.endswith("\n"):
        raise ValueError(f"{name} CSV must end with LF newline")

    for idx, ch in enumerate(text):
        if ch == "\n":
            continue
        if _is_forbidden_csv_char(ch):
            raise ValueError(f"{name} CSV contains forbidden control character U+{ord(ch):04X} at offset {idx}")

    lines = text[:-1].split("\n")
    if len(lines) < 2:
        raise ValueError(f"{name} CSV must contain a header and at least one data row")

    header = _parse_single_csv_line(lines[0], 1, name)
    if expected_headers is not None and header != expected_headers:
        raise ValueError(f"{name} CSV header mismatch")

    ncols = len(header)
    rows = []
    seen_rows = set()
    for line_no, line in enumerate(lines[1:], start=2):
        if len(line) == 0:
            raise ValueError(f"{name} CSV contains empty line at line {line_no}")
        row = _parse_single_csv_line(line, line_no, name)
        if len(row) != ncols:
            raise ValueError(f"{name} CSV line {line_no} has {len(row)} columns, expected {ncols}")
        if reject_duplicate_rows:
            if row in seen_rows:
                raise ValueError(f"{name} CSV contains duplicate row at line {line_no}")
            seen_rows.add(row)
        rows.append(row)
    return header, rows


# ==============================================================================
# 3. Raw-Component POSIX Path Resolver & Non-Blocking Regular-File I/O
# ==============================================================================
def _is_git_component(comp):
    return unicodedata.normalize("NFC", comp).casefold() == ".git"


def _resolve_existing_base_dir(base_dir, allow_macos_root_symlinks):
    if base_dir is None:
        raw_base = os.getcwd()
    else:
        raw_base = require_str(base_dir, "base_dir", min_len=1, max_len=4096)
    if not raw_base.startswith("/"):
        raise ValueError("base_dir must be an absolute POSIX path")
    if raw_base == "/":
        return "/"
    return resolve_safe_posix_path(
        raw_base,
        base_dir="/",
        allow_nonexistent_leaf=False,
        allow_macos_root_symlinks=allow_macos_root_symlinks,
    )


def resolve_safe_posix_path(raw_path, *, base_dir=None, allow_nonexistent_leaf=False, allow_macos_root_symlinks=True):
    require_str(raw_path, "raw_path", min_len=1, max_len=4096)
    require_bool(allow_nonexistent_leaf, "allow_nonexistent_leaf")
    require_bool(allow_macos_root_symlinks, "allow_macos_root_symlinks")

    for ch in raw_path:
        if ch == "\x00" or ch == "\r" or ch == "\n" or ch in ("\u0085", "\u2028", "\u2029"):
            raise ValueError("Path contains forbidden control or line-separator character")
    if "//" in raw_path:
        raise ValueError("Path contains forbidden '//' component")
    if raw_path.endswith("/"):
        raise ValueError("Path must not have a trailing '/'")
    if raw_path == "." or raw_path.endswith("/.") or "/./" in raw_path:
        raise ValueError("Path contains forbidden '.' or '/.' component")

    if raw_path.startswith("/"):
        raw_parts = raw_path[1:].split("/")
        cur = "/"
        at_root = True
    else:
        cur = _resolve_existing_base_dir(base_dir, allow_macos_root_symlinks)
        raw_parts = raw_path.split("/")
        at_root = (cur == "/")

    for comp in raw_parts:
        if len(comp) == 0:
            raise ValueError("Path contains empty component")
        if _is_git_component(comp):
            raise ValueError("Path contains forbidden '.git' component")

    just_mapped_macos_root = False
    nonexistent_leaf = None

    for idx, comp in enumerate(raw_parts):
        is_last = (idx == len(raw_parts) - 1)
        if nonexistent_leaf is not None:
            raise ValueError("Cannot traverse beneath nonexistent path component")

        if comp == ".":
            if is_last or idx > 0 or raw_path.startswith("/"):
                raise ValueError("Path contains forbidden '.' component")
            cur_st = os.lstat(cur)
            if not stat.S_ISDIR(cur_st.st_mode):
                raise ValueError("Base path is not a directory")
            just_mapped_macos_root = False
            continue

        if comp == "..":
            if just_mapped_macos_root:
                raise ValueError("Cannot traverse '..' across macOS root symlink")
            cur_st = os.lstat(cur)
            if not stat.S_ISDIR(cur_st.st_mode):
                raise ValueError("Cannot traverse '..' through non-directory")
            cur = os.path.dirname(cur)
            at_root = (cur == "/")
            just_mapped_macos_root = False
            continue

        cur_st = os.lstat(cur)
        if not stat.S_ISDIR(cur_st.st_mode):
            raise ValueError("Cannot descend through non-directory component")

        candidate = "/" + comp if cur == "/" else cur + "/" + comp
        just_mapped_macos_root = False

        if (
            at_root
            and cur == "/"
            and allow_macos_root_symlinks
            and sys.platform == "darwin"
            and comp in ("tmp", "var", "etc")
        ):
            try:
                st_root = os.lstat(candidate)
            except FileNotFoundError as exc:
                raise ValueError("Root OS path does not exist") from exc
            if stat.S_ISLNK(st_root.st_mode):
                link_target = os.readlink(candidate)
                if link_target == f"private/{comp}":
                    mapped = f"/private/{comp}"
                    st_mapped = os.lstat(mapped)
                    if stat.S_ISLNK(st_mapped.st_mode) or not stat.S_ISDIR(st_mapped.st_mode):
                        raise ValueError("macOS root symlink target is not a real directory")
                    cur = mapped
                    at_root = False
                    just_mapped_macos_root = True
                    continue

        try:
            st = os.lstat(candidate)
        except FileNotFoundError as exc:
            if allow_nonexistent_leaf and is_last:
                nonexistent_leaf = comp
                break
            raise ValueError(f"Path component does not exist: {comp}") from exc

        if stat.S_ISLNK(st.st_mode):
            raise ValueError(f"Symlink component rejected: {comp}")
        if not is_last and not stat.S_ISDIR(st.st_mode):
            raise ValueError(f"Non-directory intermediate component rejected: {comp}")

        cur = candidate
        at_root = False

    final_path = cur if nonexistent_leaf is None else (
        "/" + nonexistent_leaf if cur == "/" else cur + "/" + nonexistent_leaf
    )
    for part in final_path.split("/"):
        if part and _is_git_component(part):
            raise ValueError("Resolved path contains forbidden '.git' component")
    return final_path


def read_regular_file_bytes(path, *, max_bytes=16_000_000, bytes_cache=None):
    require_int(max_bytes, "max_bytes", lo=0, hi=100_000_000)
    if bytes_cache is not None:
        require_dict(bytes_cache, "bytes_cache")
    resolved = resolve_safe_posix_path(path, allow_nonexistent_leaf=False)
    if bytes_cache is not None and resolved in bytes_cache:
        cached = bytes_cache[resolved]
        require_bytes(cached, "cached_bytes", min_len=0, max_len=max_bytes)
        return cached

    lst = os.lstat(resolved)
    if not stat.S_ISREG(lst.st_mode):
        raise ValueError(f"Refusing to read non-regular file: {resolved}")
    if lst.st_size > max_bytes:
        raise ValueError(f"File exceeds {max_bytes}-byte limit: {resolved}")

    flags = os.O_RDONLY
    for flag_name in ("O_NOFOLLOW", "O_NONBLOCK", "O_CLOEXEC"):
        flags |= getattr(os, flag_name, 0)

    fd = os.open(resolved, flags)
    try:
        fst = os.fstat(fd)
        if not stat.S_ISREG(fst.st_mode):
            raise ValueError(f"Opened descriptor is not a regular file: {resolved}")
        if (fst.st_dev, fst.st_ino) != (lst.st_dev, lst.st_ino):
            raise ValueError(f"File identity changed between lstat and open: {resolved}")
        if fst.st_size > max_bytes:
            raise ValueError(f"File exceeds {max_bytes}-byte limit: {resolved}")

        chunks = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise ValueError(f"File grew past {max_bytes}-byte limit while reading: {resolved}")
            chunks.append(chunk)
        fst_end = os.fstat(fd)
        if (fst_end.st_dev, fst_end.st_ino) != (lst.st_dev, lst.st_ino):
            raise ValueError(f"File identity changed during read: {resolved}")
    finally:
        os.close(fd)

    data = b"".join(chunks)
    if bytes_cache is not None:
        bytes_cache[resolved] = data
    return data


def stat_dir_id(path):
    resolved = resolve_safe_posix_path(path, allow_nonexistent_leaf=False)
    st = os.lstat(resolved)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        raise ValueError(f"Not a real directory: {resolved}")
    return (st.st_dev, st.st_ino)


def stat_reg_id(path):
    resolved = resolve_safe_posix_path(path, allow_nonexistent_leaf=False)
    st = os.lstat(resolved)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        raise ValueError(f"Not a regular file: {resolved}")
    return (st.st_dev, st.st_ino)


def is_path_inside_dir_by_inode(path, ancestor_dir_id):
    require_str(path, "path", min_len=1, max_len=4096)
    require_tuple(ancestor_dir_id, "ancestor_dir_id", min_len=2, max_len=2)
    require_int(ancestor_dir_id[0], "ancestor_dir_id[0]", lo=0)
    require_int(ancestor_dir_id[1], "ancestor_dir_id[1]", lo=0)
    cur = path
    visited = set()
    while True:
        st = os.lstat(cur)
        if stat.S_ISLNK(st.st_mode):
            raise ValueError(f"Symlink encountered during inode containment walk: {cur}")
        cur_id = (st.st_dev, st.st_ino)
        if cur_id == ancestor_dir_id:
            return True
        if cur_id in visited:
            return False
        visited.add(cur_id)
        parent = os.path.dirname(cur)
        if parent == cur:
            return False
        cur = parent


# ==============================================================================
# 4. Release Integrity, Zero-Exclusion Inventory & Strict .git Validation
# ==============================================================================
def validate_git_dir(git_dir):
    require_str(git_dir, "git_dir", min_len=1, max_len=4096)
    st = os.lstat(git_dir)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        raise ValueError(".git must be a real directory (not a symlink or file)")

    top_entries = {}
    with os.scandir(git_dir) as it:
        for entry in it:
            top_entries[entry.name] = entry

    for req_file in ("HEAD", "config"):
        if req_file not in top_entries:
            raise ValueError(f".git is missing required file: {req_file}")
        fst = os.lstat(os.path.join(git_dir, req_file))
        if stat.S_ISLNK(fst.st_mode) or not stat.S_ISREG(fst.st_mode):
            raise ValueError(f".git/{req_file} must be a regular file")

    for req_dir in ("objects", "refs"):
        if req_dir not in top_entries:
            raise ValueError(f".git is missing required directory: {req_dir}")
        dst = os.lstat(os.path.join(git_dir, req_dir))
        if stat.S_ISLNK(dst.st_mode) or not stat.S_ISDIR(dst.st_mode):
            raise ValueError(f".git/{req_dir} must be a real directory")

    head_path = os.path.join(git_dir, "HEAD")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_CLOEXEC", 0)
    fd = os.open(head_path, flags)
    try:
        head_st = os.fstat(fd)
        if not stat.S_ISREG(head_st.st_mode) or head_st.st_size > 4096:
            raise ValueError(".git/HEAD invalid size or mode")
        head_chunks = []
        head_total = 0
        while True:
            chunk = os.read(fd, 4096)
            if not chunk:
                break
            head_total += len(chunk)
            if head_total > 4096:
                raise ValueError(".git/HEAD exceeds 4096-byte limit")
            head_chunks.append(chunk)
        head_raw = b"".join(head_chunks)
    finally:
        os.close(fd)
    head_txt = decode_strict_utf8_lf(head_raw, ".git/HEAD", max_bytes=4096)
    if head_txt.endswith("\n"):
        head_txt = head_txt[:-1]
    if _GIT_HEAD_RE.fullmatch(head_txt) is None:
        raise ValueError(".git/HEAD does not match valid ref or commit SHA")

    stack = [(git_dir, 0)]
    seen_entries = 0
    max_entries = 50_000
    max_depth = 32
    while stack:
        cur_dir, depth = stack.pop()
        if depth > max_depth:
            raise ValueError(".git directory nesting depth exceeds bound")
        with os.scandir(cur_dir) as it:
            for entry in it:
                seen_entries += 1
                if seen_entries > max_entries:
                    raise ValueError(".git directory entry count exceeds bound")
                est = os.lstat(entry.path)
                if stat.S_ISLNK(est.st_mode):
                    raise ValueError(f"Symlink rejected inside .git: {entry.name}")
                if stat.S_ISDIR(est.st_mode):
                    stack.append((entry.path, depth + 1))
                elif not stat.S_ISREG(est.st_mode):
                    raise ValueError(f"Special non-regular file rejected inside .git: {entry.name}")


def validate_zenodo_metadata(zdata):
    require_dict(zdata, ".zenodo.json", min_len=7, max_len=32)
    require_str(zdata.get("title"), ".zenodo.json.title", min_len=10, max_len=500)
    upload_type = require_str(zdata.get("upload_type"), ".zenodo.json.upload_type", min_len=1, max_len=64)
    if upload_type != "dataset":
        raise ValueError(f".zenodo.json upload_type mismatch: {upload_type!r}")
    version = require_str(zdata.get("version"), ".zenodo.json.version", min_len=1, max_len=32)
    if _SEMVER_TAG_RE.fullmatch(version) is None or version != EXPECTED_ZENODO_VERSION:
        raise ValueError(f".zenodo.json version must be {EXPECTED_ZENODO_VERSION!r}, got {version!r}")
    lic = require_str(zdata.get("license"), ".zenodo.json.license", min_len=1, max_len=64)
    if lic != "MIT":
        raise ValueError(f".zenodo.json license must be 'MIT', got {lic!r}")
    require_str(zdata.get("description"), ".zenodo.json.description", min_len=20, max_len=10000)

    creators = require_list(zdata.get("creators"), ".zenodo.json.creators", min_len=1, max_len=32)
    c0 = require_dict(creators[0], ".zenodo.json.creators[0]", min_len=2, max_len=16)
    cname = require_str(c0.get("name"), ".zenodo.json.creators[0].name", min_len=1, max_len=128)
    caff = require_str(c0.get("affiliation"), ".zenodo.json.creators[0].affiliation", min_len=1, max_len=256)
    corcid = require_str(c0.get("orcid"), ".zenodo.json.creators[0].orcid", min_len=19, max_len=19)
    if cname != EXPECTED_CREATOR_NAME:
        raise ValueError(f".zenodo.json creator name mismatch: {cname!r}")
    if caff != EXPECTED_CREATOR_AFFILIATION:
        raise ValueError(f".zenodo.json creator affiliation mismatch: {caff!r}")
    if _ORCID_RE.fullmatch(corcid) is None or corcid != EXPECTED_CREATOR_ORCID:
        raise ValueError(f".zenodo.json creator ORCID mismatch: {corcid!r}")

    keywords = require_list(zdata.get("keywords"), ".zenodo.json.keywords", min_len=1, max_len=64)
    for idx, kw in enumerate(keywords):
        require_str(kw, f".zenodo.json.keywords[{idx}]", min_len=1, max_len=128)

    rel_ids = require_list(zdata.get("related_identifiers"), ".zenodo.json.related_identifiers", min_len=1, max_len=64)
    for idx, item in enumerate(rel_ids):
        d = require_dict(item, f".zenodo.json.related_identifiers[{idx}]", min_len=3, max_len=16)
        require_str(d.get("identifier"), f"related_identifiers[{idx}].identifier", min_len=1, max_len=512)
        require_str(d.get("relation"), f"related_identifiers[{idx}].relation", min_len=1, max_len=64)
        require_str(d.get("resource_type"), f"related_identifiers[{idx}].resource_type", min_len=1, max_len=64)
    return zdata


def verify_release_integrity(repo_root, *, bytes_cache=None):
    resolved_root = resolve_safe_posix_path(repo_root, allow_nonexistent_leaf=False)
    root_st = os.lstat(resolved_root)
    if stat.S_ISLNK(root_st.st_mode) or not stat.S_ISDIR(root_st.st_mode):
        raise ValueError("repo_root must be a real directory")

    if bytes_cache is None:
        bytes_cache = {}
    else:
        require_dict(bytes_cache, "bytes_cache")

    found_files = []
    git_present = False

    def _scan_dir(abs_dir, rel_prefix):
        nonlocal git_present
        with os.scandir(abs_dir) as it:
            entries = sorted(it, key=lambda e: e.name)
        for entry in entries:
            name = entry.name
            if _is_git_component(name):
                if rel_prefix == "" and name == ".git":
                    validate_git_dir(entry.path)
                    git_present = True
                    continue
                raise ValueError(f"Unexpected or mis-cased .git entry rejected: {rel_prefix}{name}")

            rel_path = f"{rel_prefix}{name}"
            est = os.lstat(entry.path)
            if stat.S_ISLNK(est.st_mode):
                raise ValueError(f"Symlink rejected in repository inventory: {rel_path}")
            if stat.S_ISDIR(est.st_mode):
                if rel_prefix != "" or name not in EXPECTED_REPO_DIRS:
                    raise ValueError(f"Unexpected directory in repository inventory: {rel_path}")
                _scan_dir(entry.path, f"{rel_path}/")
            elif stat.S_ISREG(est.st_mode):
                found_files.append(rel_path)
            else:
                raise ValueError(f"Special non-regular file rejected in repository inventory: {rel_path}")

    _scan_dir(resolved_root, "")

    found_sorted = tuple(sorted(found_files))
    if found_sorted != EXPECTED_REPO_FILES:
        missing = sorted(set(EXPECTED_REPO_FILES) - set(found_sorted))
        extra = sorted(set(found_sorted) - set(EXPECTED_REPO_FILES))
        raise ValueError(f"Repository inventory mismatch (missing={missing[:5]}, extra={extra[:5]})")

    manifest_path = f"{resolved_root}/SHA256SUMS"
    manifest_raw = read_regular_file_bytes(manifest_path, max_bytes=1_000_000, bytes_cache=bytes_cache)
    manifest_text = decode_strict_utf8_lf(manifest_raw, "SHA256SUMS", max_bytes=1_000_000)
    if not manifest_text.endswith("\n"):
        raise ValueError("SHA256SUMS must end with LF newline")

    manifest_lines = manifest_text[:-1].split("\n")
    manifest_entries = {}
    manifest_order = []
    for line_no, line in enumerate(manifest_lines, start=1):
        m = _SHA256_LINE_RE.fullmatch(line)
        if m is None:
            raise ValueError(f"SHA256SUMS malformed line {line_no}")
        digest, rel_path = m.group(1), m.group(2)
        if rel_path == "SHA256SUMS":
            raise ValueError("SHA256SUMS must not list itself")
        if rel_path in manifest_entries:
            raise ValueError(f"SHA256SUMS duplicate entry: {rel_path}")
        manifest_entries[rel_path] = digest
        manifest_order.append(rel_path)

    if manifest_order != sorted(manifest_order):
        raise ValueError("SHA256SUMS entries are not strictly sorted")
    if tuple(manifest_order) != EXPECTED_MANIFEST_FILES:
        missing = sorted(set(EXPECTED_MANIFEST_FILES) - set(manifest_order))
        extra = sorted(set(manifest_order) - set(EXPECTED_MANIFEST_FILES))
        raise ValueError(f"SHA256SUMS file set mismatch (missing={missing[:5]}, extra={extra[:5]})")

    for rel_path in EXPECTED_MANIFEST_FILES:
        abs_path = f"{resolved_root}/{rel_path}"
        data = read_regular_file_bytes(abs_path, max_bytes=16_000_000, bytes_cache=bytes_cache)
        actual_sha = hashlib.sha256(data).hexdigest()
        expected_sha = manifest_entries[rel_path]
        if actual_sha != expected_sha:
            raise ValueError(f"SHA256SUMS mismatch for {rel_path}")
        if rel_path in PINNED_IMMUTABLE_SHA256:
            pinned_sha = PINNED_IMMUTABLE_SHA256[rel_path]
            if actual_sha != pinned_sha:
                raise ValueError(f"Pinned immutable digest mismatch for {rel_path}")
        if not rel_path.endswith(".png"):
            txt = decode_strict_utf8_lf(data, rel_path, max_bytes=16_000_000)
            if "\u2013" in txt or "\u2014" in txt:
                raise ValueError(f"Forbidden Unicode en/em dash found in {rel_path}")

    zenodo_path = f"{resolved_root}/.zenodo.json"
    zenodo_raw = read_regular_file_bytes(zenodo_path, max_bytes=256_000, bytes_cache=bytes_cache)
    zenodo_data = parse_strict_json(zenodo_raw, ".zenodo.json", max_bytes=256_000)
    validate_zenodo_metadata(zenodo_data)

    return {
        "repo_root": resolved_root,
        "git_present": git_present,
        "manifest_count": len(EXPECTED_MANIFEST_FILES),
        "pinned_count": len(PINNED_IMMUTABLE_SHA256),
        "zenodo": zenodo_data,
        "bytes_cache": bytes_cache,
    }


# ==============================================================================
# 5. Full PNG Structural Validator & Strict Test Builders
# ==============================================================================
def _paeth_predictor(a, b, c):
    require_int(a, "a", lo=0, hi=255)
    require_int(b, "b", lo=0, hi=255)
    require_int(c, "c", lo=0, hi=255)
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _unfilter_scanline(filter_type, raw_row, prev_row, bpp):
    require_int(filter_type, "filter_type", lo=0, hi=4)
    require_bytes(raw_row, "raw_row", min_len=1, max_len=1_000_000)
    require_bytes(prev_row, "prev_row", min_len=len(raw_row), max_len=len(raw_row))
    require_int(bpp, "bpp", lo=1, hi=8)
    n = len(raw_row)
    if filter_type == 0:
        return raw_row
    out = [0] * n
    if filter_type == 1:
        for i in range(n):
            left = out[i - bpp] if i >= bpp else 0
            out[i] = (raw_row[i] + left) & 0xFF
    elif filter_type == 2:
        for i in range(n):
            out[i] = (raw_row[i] + prev_row[i]) & 0xFF
    elif filter_type == 3:
        for i in range(n):
            left = out[i - bpp] if i >= bpp else 0
            up = prev_row[i]
            out[i] = (raw_row[i] + ((left + up) >> 1)) & 0xFF
    else:
        for i in range(n):
            left = out[i - bpp] if i >= bpp else 0
            up = prev_row[i]
            up_left = prev_row[i - bpp] if i >= bpp else 0
            out[i] = (raw_row[i] + _paeth_predictor(left, up, up_left)) & 0xFF
    return bytes(out)


def _validate_palette_indices(unfiltered_row, width, bit_depth, palette_entries):
    require_bytes(unfiltered_row, "unfiltered_row", min_len=1, max_len=1_000_000)
    require_int(width, "width", lo=1, hi=MAX_PNG_DIM)
    require_int(bit_depth, "bit_depth", lo=1, hi=8)
    if bit_depth not in (1, 2, 4, 8):
        raise ValueError(f"Invalid indexed PNG bit depth: {bit_depth}")
    require_int(palette_entries, "palette_entries", lo=1, hi=256)
    expected_len = (width * bit_depth + 7) // 8
    if len(unfiltered_row) != expected_len:
        raise ValueError("Scanline length mismatch for indexed PNG")
    if bit_depth == 8:
        if max(unfiltered_row) >= palette_entries:
            raise ValueError("Indexed PNG pixel references out-of-range palette index")
        return
    mask = (1 << bit_depth) - 1
    pixels_per_byte = 8 // bit_depth
    pix = 0
    for byte_val in unfiltered_row:
        for shift_idx in range(pixels_per_byte - 1, -1, -1):
            if pix >= width:
                break
            idx_val = (byte_val >> (shift_idx * bit_depth)) & mask
            if idx_val >= palette_entries:
                raise ValueError("Indexed PNG pixel references out-of-range palette index")
            pix += 1


def _build_chunk(ctype, data):
    require_bytes(ctype, "ctype", min_len=4, max_len=4)
    if _PNG_CHUNK_TYPE_RE.fullmatch(ctype) is None:
        raise ValueError("PNG chunk type must be 4 ASCII letters")
    require_bytes(data, "data", min_len=0, max_len=0x7FFFFFFF)
    crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)


def _build_test_png(
    width,
    height,
    *,
    bit_depth=8,
    color_type=2,
    interlace=0,
    compression=0,
    filter_method=0,
    palette=None,
    trns=None,
    scanlines=None,
    extra_chunks_before_idat=(),
    extra_chunks_after_idat=(),
    raw_idat_chunks=None,
    plte_after_trns=False,
    include_iend=True,
    trailing_bytes=b"",
):
    require_int(width, "width", lo=1, hi=MAX_PNG_DIM)
    require_int(height, "height", lo=1, hi=MAX_PNG_DIM)
    require_int(bit_depth, "bit_depth", lo=1, hi=16)
    require_int(color_type, "color_type", lo=0, hi=6)
    require_int(interlace, "interlace", lo=0, hi=1)
    require_int(compression, "compression", lo=0, hi=255)
    require_int(filter_method, "filter_method", lo=0, hi=255)
    require_bool(plte_after_trns, "plte_after_trns")
    require_bool(include_iend, "include_iend")
    require_bytes(trailing_bytes, "trailing_bytes", min_len=0, max_len=65536)

    if palette is not None:
        require_bytes(palette, "palette", min_len=0, max_len=1024)
    if trns is not None:
        require_bytes(trns, "trns", min_len=0, max_len=1024)
    require_tuple(extra_chunks_before_idat, "extra_chunks_before_idat", min_len=0, max_len=32)
    require_tuple(extra_chunks_after_idat, "extra_chunks_after_idat", min_len=0, max_len=32)

    parts = [PNG_SIGNATURE]
    ihdr = struct.pack(">IIBBBBB", width, height, bit_depth, color_type, compression, filter_method, interlace)
    parts.append(_build_chunk(b"IHDR", ihdr))

    if plte_after_trns:
        if trns is not None:
            parts.append(_build_chunk(b"tRNS", trns))
        if palette is not None:
            parts.append(_build_chunk(b"PLTE", palette))
    else:
        if palette is not None:
            parts.append(_build_chunk(b"PLTE", palette))
        if trns is not None:
            parts.append(_build_chunk(b"tRNS", trns))

    for idx, item in enumerate(extra_chunks_before_idat):
        require_tuple(item, f"extra_chunks_before_idat[{idx}]", min_len=2, max_len=2)
        parts.append(_build_chunk(item[0], item[1]))

    if scanlines is not None:
        require_tuple(scanlines, "scanlines", min_len=1, max_len=MAX_PNG_DIM)
        for idx, row in enumerate(scanlines):
            require_bytes(row, f"scanlines[{idx}]", min_len=1, max_len=1_000_000)

    if raw_idat_chunks is not None:
        require_tuple(raw_idat_chunks, "raw_idat_chunks", min_len=0, max_len=32)
        for idx, chunk_bytes in enumerate(raw_idat_chunks):
            require_bytes(chunk_bytes, f"raw_idat_chunks[{idx}]", min_len=0, max_len=10_000_000)
            parts.append(_build_chunk(b"IDAT", chunk_bytes))
    else:
        if scanlines is None:
            channels = _PNG_COLOR_CHANNELS.get(color_type, 1)
            row_bytes = (width * channels * bit_depth + 7) // 8
            raw_stream = (b"\x00" + (b"\x00" * row_bytes)) * height
        else:
            raw_stream = b"".join(scanlines)
        parts.append(_build_chunk(b"IDAT", zlib.compress(raw_stream)))

    for idx, item in enumerate(extra_chunks_after_idat):
        require_tuple(item, f"extra_chunks_after_idat[{idx}]", min_len=2, max_len=2)
        parts.append(_build_chunk(item[0], item[1]))

    if include_iend:
        parts.append(_build_chunk(b"IEND", b""))
    if trailing_bytes:
        parts.append(trailing_bytes)
    return b"".join(parts)


def validate_png_bytes(raw, name, *, expected_size=None, max_bytes=10_000_000, require_pillow=False):
    _require_label(name)
    require_int(max_bytes, "max_bytes", lo=1, hi=100_000_000)
    require_bool(require_pillow, "require_pillow")
    require_bytes(raw, name, min_len=0, max_len=max_bytes)

    exp_size = None
    if expected_size is not None:
        require_tuple(expected_size, "expected_size", min_len=2, max_len=2)
        exp_w = require_int(expected_size[0], "expected_size[0]", lo=1, hi=MAX_PNG_DIM)
        exp_h = require_int(expected_size[1], "expected_size[1]", lo=1, hi=MAX_PNG_DIM)
        exp_size = (exp_w, exp_h)

    if len(raw) < 8 + 25 + 12 or raw[:8] != PNG_SIGNATURE:
        raise ValueError(f"{name}: invalid PNG signature or truncated header")

    offset = 8
    n = len(raw)
    chunk_index = 0
    width = 0
    height = 0
    bit_depth = 0
    color_type = 0
    interlace = 0

    seen_ihdr = False
    seen_plte = False
    palette_entries = 0
    seen_trns = False
    seen_idat = False
    ended_idat = False
    seen_iend = False
    idat_parts = []

    while offset < n:
        if offset + 12 > n:
            raise ValueError(f"{name}: truncated PNG chunk header at offset {offset}")
        length = struct.unpack(">I", raw[offset:offset + 4])[0]
        if length > 0x7FFFFFFF:
            raise ValueError(f"{name}: PNG chunk length exceeds 2^31-1")
        ctype = raw[offset + 4:offset + 8]
        if _PNG_CHUNK_TYPE_RE.fullmatch(ctype) is None:
            raise ValueError(f"{name}: invalid PNG chunk type bytes")
        data_start = offset + 8
        data_end = data_start + length
        crc_end = data_end + 4
        if crc_end > n:
            raise ValueError(f"{name}: truncated PNG chunk data for {ctype.decode('ascii')}")
        cdata = raw[data_start:data_end]
        stored_crc = struct.unpack(">I", raw[data_end:crc_end])[0]
        calc_crc = zlib.crc32(ctype + cdata) & 0xFFFFFFFF
        if calc_crc != stored_crc:
            raise ValueError(f"{name}: CRC32 mismatch in {ctype.decode('ascii')} chunk")
        offset = crc_end

        if seen_iend:
            raise ValueError(f"{name}: trailing chunk after IEND")

        is_critical = (ctype[0] & 0x20) == 0
        if is_critical and ctype not in (b"IHDR", b"PLTE", b"IDAT", b"IEND"):
            raise ValueError(f"{name}: unknown critical PNG chunk {ctype.decode('ascii')}")

        if chunk_index == 0:
            if ctype != b"IHDR":
                raise ValueError(f"{name}: first PNG chunk must be IHDR")
            if length != 13:
                raise ValueError(f"{name}: IHDR length must be 13")
            width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(
                ">IIBBBBB", cdata
            )
            if width < 1 or width > MAX_PNG_DIM or height < 1 or height > MAX_PNG_DIM:
                raise ValueError(f"{name}: PNG dimensions out of bounds: {width}x{height}")
            if width * height > MAX_PNG_PIXELS:
                raise ValueError(f"{name}: PNG pixel count exceeds limit")
            if exp_size is not None and (width, height) != exp_size:
                raise ValueError(f"{name}: PNG dimensions {(width, height)} != expected {exp_size}")
            if compression != 0 or filter_method != 0 or interlace not in (0, 1):
                raise ValueError(f"{name}: unsupported IHDR compression/filter/interlace fields")
            if color_type not in _PNG_VALID_BIT_DEPTHS or bit_depth not in _PNG_VALID_BIT_DEPTHS[color_type]:
                raise ValueError(f"{name}: invalid PNG color_type={color_type} bit_depth={bit_depth}")
            seen_ihdr = True
        else:
            if ctype == b"IHDR":
                raise ValueError(f"{name}: duplicate IHDR chunk")
            if seen_idat and ctype != b"IDAT":
                ended_idat = True

            if ctype == b"PLTE":
                if seen_plte:
                    raise ValueError(f"{name}: duplicate PLTE chunk")
                if seen_idat:
                    raise ValueError(f"{name}: PLTE must appear before IDAT")
                if seen_trns:
                    raise ValueError(f"{name}: PLTE must appear before tRNS for all color types")
                if color_type in (0, 4):
                    raise ValueError(f"{name}: PLTE is forbidden for color type {color_type}")
                if length < 3 or (length % 3) != 0:
                    raise ValueError(f"{name}: PLTE length must be a positive multiple of 3")
                palette_entries = length // 3
                if palette_entries > 256:
                    raise ValueError(f"{name}: PLTE exceeds 256 entries")
                if color_type == 3 and palette_entries > (1 << bit_depth):
                    raise ValueError(f"{name}: PLTE exceeds 2**bit_depth entries")
                seen_plte = True

            elif ctype == b"tRNS":
                if seen_trns:
                    raise ValueError(f"{name}: duplicate tRNS chunk")
                if seen_idat:
                    raise ValueError(f"{name}: tRNS must appear before IDAT")
                if color_type in (4, 6):
                    raise ValueError(f"{name}: tRNS is forbidden for color type {color_type}")
                if color_type == 0:
                    if length != 2:
                        raise ValueError(f"{name}: tRNS length must be 2 for color type 0")
                    gray_sample = struct.unpack(">H", cdata)[0]
                    if gray_sample >= (1 << bit_depth):
                        raise ValueError(f"{name}: tRNS sample exceeds 2**bit_depth - 1")
                elif color_type == 2:
                    if length != 6:
                        raise ValueError(f"{name}: tRNS length must be 6 for color type 2")
                    r_s, g_s, b_s = struct.unpack(">HHH", cdata)
                    max_sample = (1 << bit_depth) - 1
                    if r_s > max_sample or g_s > max_sample or b_s > max_sample:
                        raise ValueError(f"{name}: tRNS RGB sample exceeds 2**bit_depth - 1")
                elif color_type == 3:
                    if not seen_plte:
                        raise ValueError(f"{name}: tRNS must appear after PLTE for color type 3")
                    if length > palette_entries:
                        raise ValueError(f"{name}: tRNS length exceeds PLTE entry count")
                seen_trns = True

            elif ctype == b"IDAT":
                if ended_idat:
                    raise ValueError(f"{name}: IDAT chunks must be contiguous")
                if color_type == 3 and not seen_plte:
                    raise ValueError(f"{name}: indexed PNG missing PLTE before IDAT")
                seen_idat = True
                idat_parts.append(cdata)

            elif ctype == b"IEND":
                if length != 0:
                    raise ValueError(f"{name}: IEND chunk must be empty")
                seen_iend = True

        chunk_index += 1

    if not seen_ihdr or not seen_idat or not seen_iend:
        raise ValueError(f"{name}: PNG missing required IHDR, IDAT, or IEND chunk")
    if offset != n:
        raise ValueError(f"{name}: trailing bytes after IEND")

    channels = _PNG_COLOR_CHANNELS[color_type]
    bits_per_pixel = channels * bit_depth
    bpp = max(1, (bits_per_pixel + 7) // 8)

    pass_dims = []
    expected_raw_len = 0
    if interlace == 0:
        row_bytes = (width * bits_per_pixel + 7) // 8
        pass_dims.append((width, height, row_bytes))
        expected_raw_len = height * (1 + row_bytes)
    else:
        for x0, y0, dx, dy in _ADAM7_PASSES:
            pw = (width - x0 + dx - 1) // dx if width > x0 else 0
            ph = (height - y0 + dy - 1) // dy if height > y0 else 0
            if pw > 0 and ph > 0:
                row_bytes = (pw * bits_per_pixel + 7) // 8
                pass_dims.append((pw, ph, row_bytes))
                expected_raw_len += ph * (1 + row_bytes)

    if expected_raw_len > MAX_PNG_DECOMPRESSED_BYTES:
        raise ValueError(f"{name}: decompressed PNG stream exceeds {MAX_PNG_DECOMPRESSED_BYTES} bytes")

    decomp = zlib.decompressobj()
    out_parts = []
    total_out = 0
    cap = expected_raw_len + 1
    try:
        for part in idat_parts:
            chunk = decomp.decompress(part, cap - total_out)
            total_out += len(chunk)
            if total_out > expected_raw_len:
                raise ValueError(f"{name}: decompressed IDAT stream exceeds expected length")
            if decomp.unconsumed_tail:
                raise ValueError(f"{name}: decompressed IDAT stream exceeds expected length")
            out_parts.append(chunk)
        tail = decomp.flush()
        total_out += len(tail)
        out_parts.append(tail)
    except zlib.error as exc:
        raise ValueError(f"{name}: invalid zlib stream in IDAT") from exc

    if not decomp.eof:
        raise ValueError(f"{name}: incomplete zlib stream in IDAT")
    if decomp.unused_data:
        raise ValueError(f"{name}: trailing unused bytes after IDAT zlib stream")
    if total_out != expected_raw_len:
        raise ValueError(f"{name}: decompressed IDAT length {total_out} != expected {expected_raw_len}")

    raw_pixels = b"".join(out_parts)
    pos = 0
    for pw, ph, row_bytes in pass_dims:
        prev_row = b"\x00" * row_bytes
        for _ in range(ph):
            ftype = raw_pixels[pos]
            pos += 1
            raw_row = raw_pixels[pos:pos + row_bytes]
            pos += row_bytes
            if ftype > 4:
                raise ValueError(f"{name}: invalid PNG scanline filter type {ftype}")
            unfiltered = _unfilter_scanline(ftype, raw_row, prev_row, bpp)
            if color_type == 3:
                _validate_palette_indices(unfiltered, pw, bit_depth, palette_entries)
            prev_row = unfiltered

    pil_verified = False
    pil_image_mod = None
    try:
        from PIL import Image as _PILImage
        pil_image_mod = _PILImage
    except ImportError:
        if require_pillow:
            raise ValueError(f"{name}: Pillow required for PNG verification but unavailable")
        pil_image_mod = None

    if pil_image_mod is not None:
        try:
            with pil_image_mod.open(io.BytesIO(raw)) as im_verify:
                if im_verify.format != "PNG":
                    raise ValueError(f"{name}: Pillow detected non-PNG format {im_verify.format!r}")
                im_verify.verify()
            with pil_image_mod.open(io.BytesIO(raw)) as im_load:
                if im_load.size != (width, height):
                    raise ValueError(f"{name}: Pillow size mismatch {im_load.size} != {(width, height)}")
                im_load.load()
            pil_verified = True
        except Exception as exc:
            raise ValueError(f"{name}: Pillow verification failed: {exc}") from exc

    return {
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "color_type": color_type,
        "interlace": interlace,
        "bytes": len(raw),
        "pil_verified": pil_verified,
    }


# ==============================================================================
# 6. APFS Inode Containment & Atomic Multi-Figure dir_fd Publishing
# ==============================================================================
def _apfs_alias_key(name):
    require_str(name, "name", min_len=1, max_len=255)
    return unicodedata.normalize("NFD", name).casefold()


def is_clean_png_leaf(name):
    require_str(name, "name", min_len=1, max_len=255)
    if "/" in name or "\x00" in name or ".." in name:
        return False
    if unicodedata.normalize("NFC", name) != name:
        return False
    return _CLEAN_PNG_LEAF_RE.fullmatch(name) is not None


def _fsync_dir_fd(dir_fd):
    require_int(dir_fd, "dir_fd", lo=0, max_digits=9)
    try:
        os.fsync(dir_fd)
    except OSError as exc:
        if exc.errno in _UNSUPPORTED_DIR_FSYNC_ERRNOS:
            return
        raise


def _make_unique_name(prefix, idx):
    require_str(prefix, "prefix", min_len=1, max_len=32)
    require_int(idx, "idx", lo=0, max_digits=6)
    return f".{prefix}_{os.getpid()}_{secrets.token_hex(8)}_{idx}.png"


def _write_all_fd(fd, data):
    require_int(fd, "fd", lo=0, max_digits=9)
    require_bytes(data, "data", min_len=0, max_len=100_000_000)
    view = memoryview(data)
    written = 0
    total = len(data)
    while written < total:
        n = os.write(fd, view[written:])
        if n <= 0:
            raise OSError(errno.EIO, "Short write returned zero bytes")
        written += n


def publish_figures_atomic(
    target_dir,
    figure_payloads,
    *,
    canonical_png_ids=None,
    allow_canonical_dir=False,
    mode=0o644,
):
    resolved_dir = resolve_safe_posix_path(target_dir, allow_nonexistent_leaf=False)
    expected_dir_id = stat_dir_id(resolved_dir)
    require_list(figure_payloads, "figure_payloads", min_len=1, max_len=16)
    require_bool(allow_canonical_dir, "allow_canonical_dir")
    require_int(mode, "mode", lo=0, hi=0o777)

    forbidden_inodes = set()
    if canonical_png_ids is not None:
        require_dict(canonical_png_ids, "canonical_png_ids", min_len=0, max_len=32)
        for k, v in canonical_png_ids.items():
            require_str(k, "canonical_png_ids.key", min_len=1, max_len=255)
            require_tuple(v, f"canonical_png_ids[{k}]", min_len=2, max_len=2)
            require_int(v[0], f"canonical_png_ids[{k}][0]", lo=0)
            require_int(v[1], f"canonical_png_ids[{k}][1]", lo=0)
            forbidden_inodes.add(v)

    seen_alias_keys = set()
    validated_payloads = []
    for idx, item in enumerate(figure_payloads):
        require_tuple(item, f"figure_payloads[{idx}]", min_len=2, max_len=2)
        fname, payload = item
        if not is_clean_png_leaf(fname):
            raise ValueError(f"Output filename is not a clean .png leaf name: {fname!r}")
        require_bytes(payload, f"figure_payloads[{idx}].bytes", min_len=1, max_len=10_000_000)
        akey = _apfs_alias_key(fname)
        if akey in seen_alias_keys:
            raise ValueError(f"Duplicate or APFS-colliding target filename: {fname!r}")
        seen_alias_keys.add(akey)
        validated_payloads.append((fname, payload))

    open_flags = os.O_RDONLY
    for flag_name in ("O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC"):
        open_flags |= getattr(os, flag_name, 0)
    dir_fd = os.open(resolved_dir, open_flags)
    try:
        dir_st = os.fstat(dir_fd)
        if not stat.S_ISDIR(dir_st.st_mode) or (dir_st.st_dev, dir_st.st_ino) != expected_dir_id:
            raise ValueError("Target directory changed identity before publishing")

        # Initialize all rollback/commit state BEFORE try:
        staged_tmps = []
        exact_backups = []
        alias_links = []
        moved_backups = []
        published_names = []
        staged_pairs = []

        try:
            # Phase 1: Stage all new temp files with O_CREAT | O_EXCL
            for idx, (fname, payload) in enumerate(validated_payloads):
                tmp_name = None
                tfd = None
                for _ in range(32):
                    cand = _make_unique_name("fig_tmp", idx)
                    try:
                        tfd = os.open(
                            cand,
                            os.O_WRONLY
                            | os.O_CREAT
                            | os.O_EXCL
                            | getattr(os, "O_NOFOLLOW", 0)
                            | getattr(os, "O_CLOEXEC", 0),
                            mode,
                            dir_fd=dir_fd,
                        )
                        tmp_name = cand
                        break
                    except FileExistsError:
                        continue
                if tfd is None or tmp_name is None:
                    raise OSError(errno.EEXIST, "Unable to allocate unique staging filename")
                # Append immediately after os.open, before write/fsync
                staged_tmps.append(tmp_name)
                try:
                    _write_all_fd(tfd, payload)
                    os.fsync(tfd)
                finally:
                    os.close(tfd)
                staged_pairs.append((fname, tmp_name))

            # Phase 2: Prepare ALL original-inode hardlink backups BEFORE first swap
            existing_entries = sorted(os.listdir(dir_fd))
            by_alias = {}
            for entry in existing_entries:
                by_alias.setdefault(_apfs_alias_key(entry), []).append(entry)

            bak_counter = 0
            for fname, _ in validated_payloads:
                akey = _apfs_alias_key(fname)
                matches = by_alias.get(akey, [])
                for existing in matches:
                    est = os.lstat(existing, dir_fd=dir_fd)
                    if stat.S_ISLNK(est.st_mode) or not stat.S_ISREG(est.st_mode):
                        raise ValueError(f"Refusing to overwrite non-regular entry: {existing!r}")
                    if not allow_canonical_dir and (est.st_dev, est.st_ino) in forbidden_inodes:
                        raise ValueError(f"Refusing to write to external hardlink of canonical PNG: {existing!r}")
                    bak_name = None
                    for _ in range(32):
                        cand = _make_unique_name("fig_bak", bak_counter)
                        bak_counter += 1
                        try:
                            os.link(existing, cand, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
                            bak_name = cand
                            break
                        except FileExistsError:
                            continue
                    if bak_name is None:
                        raise OSError(errno.EEXIST, "Unable to allocate unique backup hardlink")
                    if existing == fname:
                        exact_backups.append((fname, bak_name))
                    else:
                        alias_links.append((existing, bak_name))

            # Phase 3: Normalize APFS case/Unicode aliases safely before os.replace
            while alias_links:
                alias_name, bak_name = alias_links[0]
                os.unlink(alias_name, dir_fd=dir_fd)
                alias_links.pop(0)
                moved_backups.append((alias_name, bak_name))

            # Phase 4: Swap staged temp files into canonical target names
            for fname, tmp_name in staged_pairs:
                os.replace(tmp_name, fname, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
                if tmp_name in staged_tmps:
                    staged_tmps.remove(tmp_name)
                published_names.append(fname)

            # Phase 5: Verify exact target spellings and zero residual aliases
            post_entries = set(os.listdir(dir_fd))
            for fname, _ in validated_payloads:
                if fname not in post_entries:
                    raise OSError(errno.EIO, f"Published filename missing exact spelling: {fname}")
                akey = _apfs_alias_key(fname)
                for entry in post_entries:
                    if entry != fname and _apfs_alias_key(entry) == akey:
                        raise OSError(errno.EIO, f"Residual APFS alias remained after publish: {entry}")

            # Phase 6: Commit durability BEFORE unlinking backups (rollback intact!)
            _fsync_dir_fd(dir_fd)

        except BaseException as orig_exc:
            exact_keys = {_apfs_alias_key(name) for name, _ in exact_backups}
            moved_keys = {_apfs_alias_key(name) for name, _ in moved_backups}
            published_by_key = {_apfs_alias_key(name): name for name in published_names}
            rollback_errors = []

            def _restore_entry(bak_name, dest_name, *, dest_present):
                try:
                    os.replace(bak_name, dest_name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
                    return
                except OSError:
                    pass
                # Persistent os.replace fault fallback: preserve exact original inode via link/unlink.
                os.lstat(bak_name, dir_fd=dir_fd)
                if dest_present:
                    try:
                        os.unlink(dest_name, dir_fd=dir_fd)
                    except FileNotFoundError:
                        pass
                os.link(bak_name, dest_name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
                os.unlink(bak_name, dir_fd=dir_fd)

            # Restore exact-name backups for overwritten targets; unlink backups of untouched targets
            for target_name, bak_name in reversed(exact_backups):
                if target_name in published_names:
                    try:
                        _restore_entry(bak_name, target_name, dest_present=True)
                    except OSError as rerr:
                        rollback_errors.append(f"restore {target_name} from {bak_name}: {rerr}")
                else:
                    try:
                        os.unlink(bak_name, dir_fd=dir_fd)
                    except FileNotFoundError:
                        pass
                    except OSError as rerr:
                        rollback_errors.append(f"unlink unused backup {bak_name}: {rerr}")

            # Restore APFS alias backups with original spelling
            for alias_name, bak_name in reversed(moved_backups):
                akey = _apfs_alias_key(alias_name)
                pub_conflict = published_by_key.get(akey)
                if pub_conflict is not None:
                    try:
                        os.unlink(pub_conflict, dir_fd=dir_fd)
                    except FileNotFoundError:
                        pass
                    except OSError as rerr:
                        rollback_errors.append(f"unlink conflict {pub_conflict}: {rerr}")
                try:
                    _restore_entry(bak_name, alias_name, dest_present=False)
                except OSError as rerr:
                    rollback_errors.append(f"restore alias {alias_name} from {bak_name}: {rerr}")

            # Unlink newly created targets that had no prior file or alias
            for pub_name in reversed(published_names):
                akey = _apfs_alias_key(pub_name)
                if akey not in exact_keys and akey not in moved_keys:
                    try:
                        os.unlink(pub_name, dir_fd=dir_fd)
                    except FileNotFoundError:
                        pass
                    except OSError as rerr:
                        rollback_errors.append(f"unlink new target {pub_name}: {rerr}")

            # Unlink untouched alias hardlinks
            for _, bak_name in reversed(alias_links):
                try:
                    os.unlink(bak_name, dir_fd=dir_fd)
                except FileNotFoundError:
                    pass
                except OSError as rerr:
                    rollback_errors.append(f"unlink alias link {bak_name}: {rerr}")

            # Unlink remaining staged temporary files
            for tmp_name in reversed(staged_tmps):
                try:
                    os.unlink(tmp_name, dir_fd=dir_fd)
                except FileNotFoundError:
                    pass
                except OSError as rerr:
                    rollback_errors.append(f"unlink staged temp {tmp_name}: {rerr}")

            try:
                _fsync_dir_fd(dir_fd)
            except OSError:
                pass
            if rollback_errors:
                raise OSError(
                    errno.EIO,
                    f"Batch publish failed ({orig_exc}); rollback errors: {'; '.join(rollback_errors)}",
                ) from orig_exc
            raise

        # Phase 7: Post-commit backup cleanup OUTSIDE rollback except block.
        # Retry transient unlink errors; backup unlink errors must NEVER delete or revert committed targets.
        leftover_backups = []
        fsync_err = None
        for _, bak_name in list(exact_backups) + list(moved_backups):
            last_exc = None
            for _attempt in range(3):
                try:
                    os.unlink(bak_name, dir_fd=dir_fd)
                    last_exc = None
                    break
                except FileNotFoundError:
                    last_exc = None
                    break
                except OSError as exc:
                    last_exc = exc
            if last_exc is not None:
                leftover_backups.append((bak_name, last_exc))
        try:
            _fsync_dir_fd(dir_fd)
        except OSError as exc:
            fsync_err = exc
        if leftover_backups or fsync_err is not None:
            details = [f"{name} ({exc})" for name, exc in leftover_backups]
            if fsync_err is not None:
                details.append(f"post-cleanup dir fsync ({fsync_err})")
            first_errno = leftover_backups[0][1].errno if leftover_backups else fsync_err.errno
            raise OSError(
                first_errno if first_errno is not None else errno.EIO,
                f"Files committed safely, but post-commit cleanup left unrecoverable residue: {'; '.join(details)}",
            )

        return [f"{resolved_dir}/{fname}" for fname, _ in validated_payloads]
    finally:
        os.close(dir_fd)
