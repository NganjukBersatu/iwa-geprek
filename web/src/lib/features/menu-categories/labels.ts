import type { MenuGroup } from '$lib/api/types';
import { menuCategoryText } from '$lib/text/menu-categories';

export const MENU_GROUP_OPTIONS: { value: NonNullable<MenuGroup>; label: string }[] = [
	{ value: 'food', label: menuCategoryText.food },
	{ value: 'drink', label: menuCategoryText.drink }
];

export const menuGroupLabel = (group: string | null): string => MENU_GROUP_OPTIONS.find((option) => option.value === group)?.label ?? menuCategoryText.unmarked;
