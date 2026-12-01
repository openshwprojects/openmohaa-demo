// Free Base - 2D shaders: fonts, menus, HUD (CC0)
// Note: 2D pics must not use "rgbGen vertex"/"alphaGen vertex": the UI draws
// through Draw_StretchPic, whose vertex colour path overflows to ~black.

// ---------------------------------------------------------------- fonts
// R_LoadFontShader looks up gfx/fonts/<font name>; it forces the first stage
// to use the global colour/alpha, so only the blend has to be declared here.
gfx/fonts/verdana-12
{
	nomipmaps
	nopicmip
	{
		map gfx/fonts/verdana-12.tga
		blendFunc blend
	}
}
gfx/fonts/verdana-14
{
	nomipmaps
	nopicmip
	{
		map gfx/fonts/verdana-14.tga
		blendFunc blend
	}
}
gfx/fonts/facfont-20
{
	nomipmaps
	nopicmip
	{
		map gfx/fonts/facfont-20.tga
		blendFunc blend
	}
}
gfx/fonts/courier-16
{
	nomipmaps
	nopicmip
	{
		map gfx/fonts/courier-16.tga
		blendFunc blend
	}
}
gfx/fonts/freetitle-48
{
	nomipmaps
	nopicmip
	{
		map gfx/fonts/freetitle-48.tga
		blendFunc blend
	}
}
gfx/fonts/marlett
{
	nomipmaps
	nopicmip
	{
		map gfx/fonts/marlett.tga
		blendFunc blend
	}
}

// ------------------------------------------------------ intro / loading
// names requested by the client intro sequence (cl_ui.cpp)
mohaa_title
{
	nomipmaps
	nopicmip
	{
		clampmap textures/menu/title.tga
		blendFunc blend
	}
}
legal
{
	nomipmaps
	nopicmip
	{
		clampmap textures/menu/legal.tga
		blendFunc blend
	}
}
textures/menu/loading
{
	nomipmaps
	nopicmip
	{
		clampmap textures/menu/loading.tga
	}
}
textures/menu/main_bg
{
	nomipmaps
	nopicmip
	{
		clampmap textures/menu/main_bg.tga
	}
}
textures/menu/sub_bg
{
	nomipmaps
	nopicmip
	{
		clampmap textures/menu/sub_bg.tga
	}
}

// ---------------------------------------------------------------- menus
textures/menu/button
{
	nomipmaps
	nopicmip
	{
		clampmap textures/menu/button.tga
		blendFunc blend
	}
}
textures/menu/button_hover
{
	nomipmaps
	nopicmip
	{
		clampmap textures/menu/button_hover.tga
		blendFunc blend
	}
}
textures/menu/panel
{
	nomipmaps
	nopicmip
	{
		map textures/menu/panel.tga
		blendFunc blend
	}
}
textures/menu/paused
{
	nomipmaps
	nopicmip
	{
		clampmap textures/menu/paused.tga
		blendFunc blend
	}
}
textures/menu/exit
{
	nomipmaps
	nopicmip
	{
		clampmap textures/menu/exit.tga
		blendFunc blend
	}
}

// ------------------------------------------------------------------ HUD
textures/hud/compass
{
	nomipmaps
	nopicmip
	{
		clampmap textures/hud/compass.tga
		blendFunc blend
	}
}
textures/hud/compass_needle
{
	nomipmaps
	nopicmip
	{
		clampmap textures/hud/compass_needle.tga
		blendFunc blend
	}
}
textures/hud/crosshair
{
	nomipmaps
	nopicmip
	{
		clampmap textures/hud/crosshair.tga
		blendFunc blend
	}
}
textures/hud/healthbar
{
	nomipmaps
	nopicmip
	{
		map textures/hud/healthbar.tga
		blendFunc blend
	}
}
textures/hud/healthbar_bg
{
	nomipmaps
	nopicmip
	{
		clampmap textures/hud/healthbar_bg.tga
		blendFunc blend
	}
}
textures/hud/ammo_bg
{
	nomipmaps
	nopicmip
	{
		clampmap textures/hud/ammo_bg.tga
		blendFunc blend
	}
}
