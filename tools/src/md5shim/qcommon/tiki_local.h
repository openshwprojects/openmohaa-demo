/*
 * Compatibility header for code/tools/md5_2_skX.
 *
 * md5_2_skX (2012) includes "../../qcommon/tiki_local.h", a header that no
 * longer exists in the OpenMoHAA tree.  The build adds an include directory
 * from which that relative path resolves to this file, so no engine file has
 * to change.  Layouts match the current loaders:
 *   SKD v5 -> code/tiki/tiki_shared.h (skelHeader_t, skelSurface_t, ...)
 *   SKC v13 -> code/skeletor/skeletor_animation_file_format.h
 */
#pragma once

#define SKD_IDENT         (*(int *)"SKMD")
#define SKD_VERSION       5
#define SKD_SURFACE_IDENT (*(int *)"SKLS")
#define SKC_IDENT         (*(int *)"SKAN")
#define SKC_VERSION       13
#define SKC_MAX_CHANNEL_CHARS 32
#define JT_POSROT_SKC     1  /* SKELBONE_POSROT */

/* bone_t { vec3_t p; quat_t q; } still lives in qcommon/q_shared.h */

typedef struct {
    int  ident;
    int  version;
    char name[64];
    int  numSurfaces;
    int  numBones;
    int  ofsBones;
    int  ofsSurfaces;
    int  ofsEnd;
    int  lodIndex[10];
    int  numBoxes;
    int  ofsBoxes;
    int  numMorphTargets;
    int  ofsMorphTargets;
} skdHeader_t;

typedef struct {
    char name[32];
    char parent[32];
    int  jointType;
    int  ofsValues;   /* ofsBaseData */
    int  ofsChannels; /* ofsChannelNames */
    int  ofsRefs;     /* ofsBoneNames */
    int  ofsEnd;
} skdBone_t;

typedef struct {
    int  ident;
    char name[64];
    int  numTriangles;
    int  numVerts;
    int  staticSurfProcessed;
    int  ofsTriangles;
    int  ofsVerts;
    int  ofsCollapse;
    int  ofsEnd;
    int  ofsCollapseIndex;
} skdSurface_t;

typedef struct {
    vec3_t normal;
    vec2_t texCoords;
    int    numWeights;
    int    numMorphs;
} skdVertex_t;

typedef struct {
    int    boneIndex;
    float  boneWeight;
    vec3_t offset;
} skdWeight_t;

typedef struct {
    int    morphIndex;
    vec3_t offset;
} skdMorph_t;

typedef struct {
    int indexes[3];
} skdTriangle_t;

typedef struct {
    int    ident;
    int    version;
    int    flags;
    int    ofsEnd;      /* nBytesUsed */
    float  frameTime;
    vec3_t totalDelta;
    float  totalAngleDelta;
    int    numChannels;
    int    ofsChannels; /* ofsChannelNames */
    int    numFrames;
} skcHeader_t;

typedef struct {
    vec3_t bounds[2];
    float  radius;
    vec3_t delta;
    float  unknown;     /* angleDelta */
    int    ofsValues;   /* iOfsChannels */
} skcFrame_t;
