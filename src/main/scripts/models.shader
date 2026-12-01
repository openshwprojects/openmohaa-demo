// Free Base - model skins and effect sprites (CC0)

models/player/freesoldier/allied
{
	{
		map models/player/freesoldier/atlas.tga
		rgbGen lightingGrid
	}
}

models/player/freesoldier/axis
{
	{
		map models/player/freesoldier/atlas_axis.tga
		rgbGen lightingGrid
	}
}

models/weapons/service_pistol/skin
{
	{
		map models/weapons/service_pistol/atlas.tga
		rgbGen lightingGrid
	}
}

models/items/skin
{
	{
		map models/items/atlas.tga
		rgbGen lightingGrid
	}
}

// sprites: a ".spr" model name resolves to the shader of the same name
textures/sprites/muzzleflash
{
	spritegen parallel_oriented
	spritescale 0.4
	cull none
	nomipmaps
	{
		clampmap textures/sprites/muzzleflash.tga
		blendFunc add
		rgbGen vertex
	}
}

textures/sprites/smokepuff
{
	spritegen parallel_oriented
	spritescale 0.3
	cull none
	{
		clampmap textures/sprites/smokepuff.tga
		blendFunc blend
		rgbGen vertex
		alphaGen vertex
	}
}

textures/decals/bullethole
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}

// bullet hole decals: the client looks up bhole_<surface> (cg_parsemsg.cpp)
bhole_stone
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}
bhole_wood
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}
bhole_metal
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}
bhole_dirt
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}
bhole_grass
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}
bhole_mud
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}
bhole_paper
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}
bhole_glass
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}
bhole_snow
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}
bhole_carpet
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}
bhole_grill
{
	polygonOffset
	{
		clampmap textures/decals/bullethole.tga
		blendFunc blend
		rgbGen identity
	}
}

// blob shadows (cg_shadows 1)
markShadow
{
	polygonOffset
	{
		clampmap textures/decals/shadow.tga
		blendFunc GL_ZERO GL_ONE_MINUS_SRC_COLOR
		rgbGen exactVertex
	}
}
footShadow
{
	polygonOffset
	{
		clampmap textures/decals/shadow.tga
		blendFunc GL_ZERO GL_ONE_MINUS_SRC_COLOR
		rgbGen exactVertex
	}
}

// ---------------------------------------------------------------------------
// shaders the renderer / client always register
// ---------------------------------------------------------------------------
flare
{
	cull none
	nomipmaps
	{
		clampmap textures/sprites/flare.tga
		blendFunc add
		rgbGen vertex
	}
}

textures/sprites/corona
{
	cull none
	nomipmaps
	{
		clampmap textures/sprites/corona.tga
		blendFunc add
		rgbGen vertex
	}
}

// "ripple.spr" (wake marks on water)
ripple
{
	spritegen parallel_oriented
	cull none
	{
		clampmap textures/sprites/ripple.tga
		blendFunc blend
		rgbGen vertex
		alphaGen vertex
	}
}

// volumetric smoke sources ("VSSSource.spr", "VSSSource2.spr")
VSSSource
{
	spritegen parallel_oriented
	cull none
	{
		clampmap textures/sprites/smokepuff.tga
		blendFunc blend
		rgbGen vertex
		alphaGen vertex
	}
}

VSSSource2
{
	spritegen parallel_oriented
	cull none
	{
		clampmap textures/sprites/smokepuff.tga
		blendFunc blend
		rgbGen vertex
		alphaGen vertex
	}
}

// sun lens flare elements (global/lensflaredefs.txt)
textures/sprites/sunglow
{
	cull none
	nomipmaps
	nopicmip
	{
		clampmap textures/sprites/sunglow.tga
		blendFunc add
		rgbGen vertex
	}
}

textures/sprites/flarering
{
	cull none
	nomipmaps
	nopicmip
	{
		clampmap textures/sprites/flarering.tga
		blendFunc add
		rgbGen vertex
	}
}

textures/sprites/flaredisc
{
	cull none
	nomipmaps
	nopicmip
	{
		clampmap textures/sprites/flaredisc.tga
		blendFunc add
		rgbGen vertex
	}
}

// invisible surface of the effect-only dummy model (models/fx/dummy)
models/fx/dummy/invisible
{
	surfaceparm nodraw
	{
		map models/fx/dummy/blank.tga
		blendFunc GL_ZERO GL_ONE
	}
}
