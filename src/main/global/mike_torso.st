//
// Free Base player state machine - torso / weapons (CC0)
//
// Torso ("action") animations only carry upper-body channels, so they blend
// over whatever the legs state machine is playing.
//
// Weapon flow:
//   NEW_WEAPON            -> (PUTAWAY_WEAPON) -> RAISE_WEAPON (activatenewweapon)
//   +ATTACK_PRIMARY        -> FIRE_WEAPON  ("fire mainhand primary"; the weapon's
//                             "fire" animation runs the "shoot" frame command)
//   RELOAD / empty clip    -> RELOAD_WEAPON ("reloadweapon mainhand"; the weapon's
//                             "reload" animation runs "clip_fill")
//

state STAND
{
	movetype legs

	entrycommands
	{
		viewmodelanim idle
	}

	action
	{
		pistol_idle : IS_WEAPONCLASS_ACTIVE "mainhand" "pistol"
		none        : default
	}

	states
	{
		KILLED         : KILLED
		PUTAWAY_WEAPON : NEW_WEAPON ANY_WEAPON_ACTIVE "mainhand"
		RAISE_WEAPON   : NEW_WEAPON
		PUTAWAY_WEAPON : PUTAWAYMAIN
		RELOAD_WEAPON  : RELOAD
		RELOAD_WEAPON  : ANY_WEAPON_ACTIVE "mainhand" !HAS_AMMO_IN_CLIP "mainhand" HAS_AMMO "mainhand"
		FIRE_WEAPON    : +ATTACK_PRIMARY IS_WEAPON_READY_TO_FIRE "mainhand"
	}
}

state RAISE_WEAPON
{
	movetype legs

	entrycommands
	{
		activatenewweapon
		viewmodelanim pullout
	}

	action
	{
		pistol_raise : default
	}

	states
	{
		KILLED : KILLED
		STAND  : ANIMDONE_TORSO
	}
}

state PUTAWAY_WEAPON
{
	movetype legs

	entrycommands
	{
		viewmodelanim putaway
	}

	action
	{
		pistol_lower : default
	}

	states
	{
		KILLED       : KILLED
		PUTAWAY_DONE : ANIMDONE_TORSO
	}
}

state PUTAWAY_DONE
{
	movetype legs

	entrycommands
	{
		deactivateweapon mainhand
	}

	action
	{
		none : default
	}

	states
	{
		KILLED       : KILLED
		RAISE_WEAPON : NEW_WEAPON
		STAND        : default
	}
}

state FIRE_WEAPON
{
	movetype legs

	entrycommands
	{
		fire mainhand primary
		viewmodelanim fire 1
	}

	action
	{
		pistol_fire : default
	}

	states
	{
		KILLED : KILLED
		STAND  : ANIMDONE_TORSO
	}
}

state RELOAD_WEAPON
{
	movetype legs

	entrycommands
	{
		reloadweapon mainhand
		viewmodelanim reload
	}

	action
	{
		pistol_reload : default
	}

	states
	{
		KILLED : KILLED
		STAND  : ANIMDONE_TORSO
	}
}

state KILLED
{
	movetype legs

	entrycommands
	{
		viewmodelanim idle
	}

	action
	{
		none : default
	}

	states
	{
	}
}
