import unittest
from unittest.mock import AsyncMock, Mock, patch

from gdo.core.GDO_User import GDO_User
from gdo.payment.GDO_Order import GDO_Order
from gdo.payment_admin.module_payment_admin import module_payment_admin
from gdo.ui.GDT_Error import GDT_Error


class ProcessorTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.module = module_payment_admin()
        self.user = Mock()

    def test_roles(self):
        for admin, staff, enabled, expected in [
            (True, False, False, True), (False, True, False, False),
            (False, True, True, True), (False, False, True, False),
        ]:
            with self.subTest(admin=admin, staff=staff, enabled=enabled):
                self.user.is_admin.return_value = admin
                self.user.is_staff.return_value = staff
                with patch.object(self.module, 'get_config_value', return_value=enabled):
                    self.assertEqual(expected, bool(self.module.can_approve(self.user)))

    async def test_unauthorized_direct_invocation(self):
        with patch.object(GDO_User, 'current', return_value=self.user), \
                patch.object(self.module, 'can_approve', return_value=False), \
                patch.object(GDO_Order, 'for_user') as lookup:
            self.assertIsInstance(await self.module.start_payment(Mock()), GDT_Error)
            lookup.assert_not_called()

    async def test_foreign_order_rejected(self):
        with patch.object(GDO_User, 'current', return_value=self.user), \
                patch.object(self.module, 'can_approve', return_value=True), \
                patch.object(GDO_Order, 'for_user', side_effect=ValueError):
            self.assertIsInstance(await self.module.start_payment(Mock()), GDT_Error)

    async def test_fulfilment_and_refresh(self):
        order = Mock()
        order.gdo_val.return_value = 'token'
        order.complete = AsyncMock(return_value=True)
        with patch.object(GDO_User, 'current', return_value=self.user), \
                patch.object(self.module, 'can_approve', return_value=True), \
                patch.object(GDO_Order, 'for_user', return_value=order) as lookup, \
                patch('gdo.payment_admin.module_payment_admin.GDO_UserSetting.load_for_user', return_value={'credits': '500'}), \
                patch('gdo.payment_admin.module_payment_admin.Cache.update_for'), \
                patch('gdo.payment_admin.module_payment_admin.IPC.send') as send:
            await self.module.start_payment(order)
            lookup.assert_called_once_with('token', self.user)
            order.complete.assert_awaited_once_with('admin-token', processor='payment_admin')
            send.assert_called_once_with('base.ipc_uset', (self.user.get_id(), 'credits', '500'))
